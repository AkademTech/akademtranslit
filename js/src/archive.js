// The ZIP file of a document, read and written in memory (0.11.0). A port of
// src/akademtranslit/archive.py; the docstrings there are the documentation,
// and the two take and refuse the same files.
//
// Entries are inflated and deflated with the streams of the platform,
// DecompressionStream and CompressionStream with "deflate-raw", so what reads
// or writes an entry is async. An entry that does not change keeps its
// compressed bytes; a changed one may be compressed to other bytes than
// Python's zlib gives, of the same content.

/**
 * A file that convertDocument() does not convert. ``code`` says why:
 * "not-a-document", "old-format", "encrypted", "unsupported-format",
 * "damaged", "not-utf-8" or "too-large" (see archive.py, DocumentError).
 */
export class DocumentError extends RangeError {
  constructor(code, message) {
    super(message);
    this.name = "DocumentError";
    this.code = code;
  }
}

/** The most entries an archive may have. */
export const MAX_ENTRIES = 20_000;

const OLE = 0xe011cfd0;
const LOCAL = 0x04034b50;
const CENTRAL = 0x02014b50;
const END = 0x06054b50;
const LAST = 0xffffffff;

const STORED = 0;
const DEFLATED = 8;

// Bits of the general purpose flags.
const ENCRYPTED = 0x0001 | 0x0040 | 0x2000;
const DESCRIPTOR = 0x0008;

// How much of an entry is given to the stream at a time.
const CHUNK = 16 * 1024;

const u16 = (data, at) => data[at] | (data[at + 1] << 8);
const u32 = (data, at) => (u16(data, at) | (u16(data, at + 2) << 16)) >>> 0;

const damaged = (what) => new DocumentError("damaged", `a damaged ZIP file: ${what}`);

const CRC_TABLE = new Uint32Array(256).map((_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? (n >>> 1) ^ 0xedb88320 : n >>> 1;
  return n;
});

/** The CRC-32 of ``data``, going on from ``crc``. */
function crc32(data, crc = 0) {
  crc = ~crc;
  for (let i = 0; i < data.length; i++) crc = CRC_TABLE[(crc ^ data[i]) & 0xff] ^ (crc >>> 8);
  return ~crc >>> 0;
}

/** Each byte as the character of its number (not TextDecoder's latin1, which is Windows-1252). */
export function latin1(bytes) {
  let out = "";
  for (const byte of bytes) out += String.fromCharCode(byte);
  return out;
}

const UTF_8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

/** The name as text: UTF-8, or Latin-1 when it is not. */
function nameOf(raw) {
  try {
    return UTF_8.decode(raw);
  } catch {
    return latin1(raw);
  }
}

/** Where the end of central directory record starts: the last one whose comment ends where the file does. */
function endRecord(data) {
  const first = Math.max(0, data.length - 22 - 0xffff);
  for (let at = data.length - 22; at >= first; at--) {
    if (u32(data, at) === END && at + 22 + u16(data, at + 20) === data.length) return at;
  }
  throw damaged("no end of central directory");
}

/**
 * The entries of ``data``, a Uint8Array, in the order of the central
 * directory. Their data is not unpacked; ``maxUnpacked`` is compared with the
 * sum of the sizes the archive gives.
 */
export function readArchive(data, maxUnpacked) {
  const signature = data.length < 4 ? 0 : u32(data, 0);
  if (signature === OLE) {
    throw new DocumentError(
      "old-format",
      "an OLE file: an old .doc, .xls or .ppt, or a document with a password; save it as DOCX, XLSX or PPTX",
    );
  }
  if (signature !== LOCAL && signature !== END) {
    throw new DocumentError("not-a-document", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file");
  }
  const end = endRecord(data);
  const [count, length, first] = [u16(data, end + 10), u32(data, end + 12), u32(data, end + 16)];
  if (count === 0xffff || length === LAST || first === LAST) {
    throw new DocumentError("unsupported-format", "a ZIP64 file");
  }
  if (u32(data, end + 4) !== 0 || u16(data, end + 8) !== count) throw damaged("more than one disk");
  if (first + length > end) throw damaged("the central directory");
  if (count > MAX_ENTRIES) throw new DocumentError("too-large", `${count} entries; at most ${MAX_ENTRIES}`);

  const entries = [];
  const names = new Set();
  let total = 0;
  let at = first;
  for (let n = 0; n < count; n++) {
    if (at + 46 > first + length || u32(data, at) !== CENTRAL) throw damaged("the central directory");
    const rawName = data.subarray(at + 46, at + 46 + u16(data, at + 28));
    const packed = u32(data, at + 20);
    const entry = {
      name: nameOf(rawName),
      rawName,
      made: u16(data, at + 4),
      needed: u16(data, at + 6),
      flags: u16(data, at + 8),
      method: u16(data, at + 10),
      time: data.subarray(at + 12, at + 16),
      crc: u32(data, at + 16),
      size: u32(data, at + 24),
      internal: data.subarray(at + 36, at + 38),
      external: data.subarray(at + 38, at + 42),
      header: u32(data, at + 42),
      packed,
      data: null, // until its place is known
    };
    at += 46 + u16(data, at + 28) + u16(data, at + 30) + u16(data, at + 32);
    if (at > first + length) throw damaged("the central directory");
    if ([packed, entry.size, entry.header].includes(LAST)) {
      throw new DocumentError("unsupported-format", "a ZIP64 file");
    }
    if (entry.flags & ENCRYPTED) throw new DocumentError("encrypted", `an encrypted entry: ${entry.name}`);
    if (entry.method !== STORED && entry.method !== DEFLATED) {
      throw damaged(`compression method ${entry.method}: ${entry.name}`);
    }
    const key = latin1(rawName);
    if (names.has(key)) throw damaged(`two entries of one name: ${entry.name}`);
    names.add(key);
    total += entry.size;
    if (total > maxUnpacked) throw new DocumentError("too-large", `more than ${maxUnpacked} bytes unpacked`);
    entries.push(entry);
  }
  if (at !== first + length) throw damaged("the central directory");

  // The data of each, in the order of the file: no two may share bytes.
  let last = 0;
  for (const entry of [...entries].sort((a, b) => a.header - b.header)) {
    const from = entry.header;
    const misplaced = () => damaged(`no entry where it should be: ${entry.name}`);
    if (from < last || from + 30 > first || u32(data, from) !== LOCAL) throw misplaced();
    const name = u16(data, from + 26);
    const start = from + 30 + name + u16(data, from + 28);
    last = start + entry.packed;
    if (last > first || name !== entry.rawName.length) throw misplaced();
    for (let i = 0; i < name; i++) if (data[from + 30 + i] !== entry.rawName[i]) throw misplaced();
    entry.data = data.subarray(start, last);
  }
  return entries;
}

/** The chunks of ``parts``, Uint8Arrays, as one. */
function joinedBytes(parts) {
  let size = 0;
  for (const part of parts) size += part.length;
  const out = new Uint8Array(size);
  let at = 0;
  for (const part of parts) {
    out.set(part, at);
    at += part.length;
  }
  return out;
}

/**
 * Give ``data`` to ``stream``, a CompressionStream or a DecompressionStream,
 * and each chunk that comes out to ``take``. An error of the stream or of
 * ``take`` stops both ends.
 */
async function through(stream, data, take) {
  const writer = stream.writable.getWriter();
  const reader = stream.readable.getReader();
  const writing = (async () => {
    for (let at = 0; at < data.length; at += CHUNK) await writer.write(data.subarray(at, at + CHUNK));
    await writer.close();
  })();
  // An error of the stream comes out of the reader too; this one is waited for below.
  writing.catch(() => {});
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      take(value);
    }
  } catch (error) {
    reader.cancel(error).catch(() => {});
    throw error;
  }
  await writing;
}

/**
 * The bytes of ``entry`` unpacked, its size and its checksum compared with
 * those the archive gives; with ``keep`` false, compared only.
 */
export async function unpack(entry, keep = true) {
  if (entry.method === STORED) {
    if (entry.data.length !== entry.size || crc32(entry.data) !== entry.crc) throw damaged(`checksum: ${entry.name}`);
    return entry.data;
  }
  const out = [];
  let size = 0;
  let crc = 0;
  try {
    await through(new DecompressionStream("deflate-raw"), entry.data, (piece) => {
      size += piece.length;
      if (size > entry.size) throw new DocumentError("too-large", `an entry longer than it says: ${entry.name}`);
      crc = crc32(piece, crc);
      if (keep) out.push(piece);
    });
  } catch (error) {
    if (error instanceof DocumentError) throw error;
    throw damaged(`compressed data: ${entry.name}`);
  }
  if (size !== entry.size || crc !== entry.crc) throw damaged(`checksum: ${entry.name}`);
  return joinedBytes(out);
}

async function pack(data) {
  const out = [];
  await through(new CompressionStream("deflate-raw"), data, (piece) => out.push(piece));
  return joinedBytes(out);
}

/** The bytes of ``fields``, [value, size] pairs, little-endian. */
function numbers(...fields) {
  const out = [];
  for (const [value, size] of fields) for (let k = 0; k < size; k++) out.push((value >>> (8 * k)) & 0xff);
  return Uint8Array.from(out);
}

/**
 * The archive of ``entries``, in their order, with the bytes that
 * ``changed``, a Map, has for a name in place of the entry's; an entry that
 * is not there keeps its compressed bytes. Each keeps its method.
 */
export async function writeArchive(entries, changed) {
  const out = [];
  const central = [];
  let at = 0;
  for (const entry of entries) {
    let { data, size, crc } = entry;
    if (changed.has(entry.name)) {
      data = changed.get(entry.name);
      size = data.length;
      crc = crc32(data);
      if (entry.method === DEFLATED) data = await pack(data);
    }
    if (Math.max(at, data.length, size) >= LAST) {
      throw new DocumentError("too-large", "the converted document needs ZIP64");
    }
    // The fields that both headers have, from the version needed to the length of the name.
    const common = [
      numbers([entry.needed, 2], [entry.flags & ~DESCRIPTOR, 2], [entry.method, 2]),
      entry.time,
      numbers([crc, 4], [data.length, 4], [size, 4], [entry.rawName.length, 2]),
    ];
    central.push(
      numbers([CENTRAL, 4], [entry.made, 2]),
      ...common,
      new Uint8Array(6),
      entry.internal,
      entry.external,
      numbers([at, 4]),
      entry.rawName,
    );
    out.push(numbers([LOCAL, 4]), ...common, new Uint8Array(2), entry.rawName, data);
    at += 30 + entry.rawName.length + data.length;
  }
  const directory = joinedBytes(central);
  if (at + directory.length >= LAST) throw new DocumentError("too-large", "the converted document needs ZIP64");
  const count = entries.length;
  out.push(
    directory,
    numbers([END, 4], [0, 4], [count, 2], [count, 2], [directory.length, 4], [at, 4], [0, 2]),
  );
  return joinedBytes(out);
}
