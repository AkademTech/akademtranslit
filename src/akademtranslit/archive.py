"""The ZIP file of a document, read and written in memory (0.11.0).

:mod:`akademtranslit.documents` uses it for DOCX, PPTX, XLSX, ODT, ODP and
ODS, which are ZIP files. Written here and not with :mod:`zipfile` for three
reasons: an entry that does not change keeps its compressed bytes as they were; every
fault of a file is a :class:`DocumentError` with a code, never another
exception; and the JavaScript port (``archive.js``) has the same rules, so
the two take and refuse the same files.

Nothing is written to the file system, and the names of the entries are only
compared, never used as paths. What is refused: ZIP64, more than one disk, an
encrypted entry, two entries of one name, entries that share bytes, an entry
whose name in the central directory is not the one before its data, a method
other than stored and deflated. :func:`unpack` checks the size and the CRC-32
of an entry and stops as soon as it is longer than the archive says.

What is not kept, for an entry or the archive, is what holds no part of the
document: extra fields (other time stamps, padding), comments, and the data
descriptors after the data, whose numbers go into the header before it.
"""

from __future__ import annotations

import zlib


class DocumentError(ValueError):
    """A file that :func:`~akademtranslit.documents.convert_document` does
    not convert. ``code`` says why:

    ``not-a-document``
        not a ZIP file, so none of the formats;
    ``old-format``
        an OLE file: ``.doc``, ``.xls`` or ``.ppt``, or a DOCX, XLSX or PPTX with a password;
    ``encrypted``
        an encrypted entry, or an ODF document with a password;
    ``unsupported-format``
        another ZIP file (``.xlsb``), a ZIP64 one, or not of the ``format`` given;
    ``damaged``
        a broken ZIP file, or a part that is not well-formed XML or has a
        ``<!DOCTYPE``;
    ``not-utf-8``
        an HTML or another text file that is not UTF-8, or names another encoding;
    ``too-large``
        more than ``max_unpacked`` bytes unpacked, more than
        :data:`MAX_ENTRIES` entries, or an entry longer than it says.
    """

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code

    def __reduce__(self):
        return type(self), (self.code, str(self))


#: The most entries an archive may have.
MAX_ENTRIES = 20_000

_OLE = b"\xd0\xcf\x11\xe0"
_LOCAL = b"PK\x03\x04"
_CENTRAL = b"PK\x01\x02"
_END = b"PK\x05\x06"

STORED = 0
DEFLATED = 8

# Bits of the general purpose flags.
_ENCRYPTED = 0x0001 | 0x0040 | 0x2000
_DESCRIPTOR = 0x0008

# How much of an entry is unpacked at a time: a deflated byte gives at most
# 1032, so what is over the limit is never more than 17 MB.
_CHUNK = 16 * 1024


class Entry:
    """One entry: the fields of the central directory that are written back,
    ``name`` as text, and ``data``, its bytes in the archive."""

    __slots__ = (
        "name", "raw_name", "made", "needed", "flags", "method", "time", "crc", "size", "internal", "external",
        "header", "data",
    )


def _number(data: bytes, at: int, size: int) -> int:
    return int.from_bytes(data[at:at + size], "little")


def _bytes(value: int, size: int) -> bytes:
    return value.to_bytes(size, "little")


def _damaged(what: str) -> DocumentError:
    return DocumentError("damaged", f"a damaged ZIP file: {what}")


def _name(raw: bytes) -> str:
    """The name as text: UTF-8, or Latin-1 when it is not. The names that
    matter are ASCII."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _end_record(data: bytes) -> int:
    """Where the end of central directory record starts: the last one whose
    comment ends where the file does."""
    size = len(data)
    first = max(0, size - 22 - 0xFFFF)
    at = data.rfind(_END, first)
    while at >= 0:
        if at + 22 <= size and at + 22 + _number(data, at + 20, 2) == size:
            return at
        at = data.rfind(_END, first, at + 3)
    raise _damaged("no end of central directory")


def read_archive(data: bytes, max_unpacked: int) -> list:
    """The entries of ``data``, in the order of the central directory, as
    :class:`Entry`. Their data is not unpacked; ``max_unpacked`` is compared
    with the sum of the sizes the archive gives."""
    if data[:4] == _OLE:
        raise DocumentError(
            "old-format", "an OLE file: an old .doc, .xls or .ppt, or a document with a password; save it as DOCX, XLSX or PPTX"
        )
    if data[:4] not in (_LOCAL, _END):
        raise DocumentError("not-a-document", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file")
    end = _end_record(data)
    count, length, first = _number(data, end + 10, 2), _number(data, end + 12, 4), _number(data, end + 16, 4)
    if count == 0xFFFF or length == 0xFFFFFFFF or first == 0xFFFFFFFF:
        raise DocumentError("unsupported-format", "a ZIP64 file")
    if data[end + 4:end + 8] != bytes(4) or _number(data, end + 8, 2) != count:
        raise _damaged("more than one disk")
    if first + length > end:
        raise _damaged("the central directory")
    if count > MAX_ENTRIES:
        raise DocumentError("too-large", f"{count} entries; at most {MAX_ENTRIES}")

    entries = []
    names = set()
    total = 0
    at = first
    for _ in range(count):
        if at + 46 > first + length or data[at:at + 4] != _CENTRAL:
            raise _damaged("the central directory")
        entry = Entry()
        entry.made, entry.needed = _number(data, at + 4, 2), _number(data, at + 6, 2)
        entry.flags, entry.method = _number(data, at + 8, 2), _number(data, at + 10, 2)
        entry.time, entry.crc = data[at + 12:at + 16], _number(data, at + 16, 4)
        packed, entry.size = _number(data, at + 20, 4), _number(data, at + 24, 4)
        name, extra, comment = (_number(data, at + k, 2) for k in (28, 30, 32))
        entry.internal, entry.external = data[at + 36:at + 38], data[at + 38:at + 42]
        entry.header = _number(data, at + 42, 4)
        entry.raw_name = data[at + 46:at + 46 + name]
        entry.name = _name(entry.raw_name)
        at += 46 + name + extra + comment
        if at > first + length:
            raise _damaged("the central directory")
        if 0xFFFFFFFF in (packed, entry.size, entry.header):
            raise DocumentError("unsupported-format", "a ZIP64 file")
        if entry.flags & _ENCRYPTED:
            raise DocumentError("encrypted", f"an encrypted entry: {entry.name}")
        if entry.method not in (STORED, DEFLATED):
            raise _damaged(f"compression method {entry.method}: {entry.name}")
        if entry.raw_name in names:
            raise _damaged(f"two entries of one name: {entry.name}")
        names.add(entry.raw_name)
        total += entry.size
        if total > max_unpacked:
            raise DocumentError("too-large", f"more than {max_unpacked} bytes unpacked")
        entry.data = packed  # its length, until its place is known
        entries.append(entry)
    if at != first + length:
        raise _damaged("the central directory")

    # The data of each, in the order of the file: no two may share bytes.
    last = 0
    view = memoryview(data)
    for entry in sorted(entries, key=lambda entry: entry.header):
        at = entry.header
        if at < last or at + 30 > first or data[at:at + 4] != _LOCAL:
            raise _damaged(f"no entry where it should be: {entry.name}")
        name, extra = _number(data, at + 26, 2), _number(data, at + 28, 2)
        start = at + 30 + name + extra
        last = start + entry.data
        if last > first or data[at + 30:at + 30 + name] != entry.raw_name:
            raise _damaged(f"no entry where it should be: {entry.name}")
        entry.data = view[start:last]
    return entries


def unpack(entry: Entry, keep: bool = True) -> bytes:
    """The bytes of ``entry`` unpacked, its size and its checksum compared
    with those the archive gives; with ``keep=False``, compared only."""
    if entry.method == STORED:
        if len(entry.data) != entry.size or zlib.crc32(entry.data) != entry.crc:
            raise _damaged(f"checksum: {entry.name}")
        return bytes(entry.data) if keep else b""
    stream = zlib.decompressobj(-zlib.MAX_WBITS)
    out = []
    size = crc = 0
    try:
        for at in range(0, len(entry.data), _CHUNK):
            piece = stream.decompress(entry.data[at:at + _CHUNK])
            size += len(piece)
            if size > entry.size:
                raise DocumentError("too-large", f"an entry longer than it says: {entry.name}")
            crc = zlib.crc32(piece, crc)
            if keep:
                out.append(piece)
    except zlib.error:
        raise _damaged(f"compressed data: {entry.name}") from None
    if not stream.eof or stream.unused_data or size != entry.size or crc != entry.crc:
        raise _damaged(f"checksum: {entry.name}")
    return b"".join(out)


def _pack(data: bytes) -> bytes:
    stream = zlib.compressobj(6, zlib.DEFLATED, -zlib.MAX_WBITS)
    return stream.compress(data) + stream.flush()


def write_archive(entries: list, changed: dict) -> bytes:
    """The archive of ``entries``, in their order, with the bytes that
    ``changed`` has for a name (``Entry.name``) in place of the entry's; an
    entry that is not there keeps its compressed bytes. Each keeps its method,
    so ``mimetype`` of ODF stays stored."""
    out = []
    central = []
    at = 0
    for entry in entries:
        data, size, crc = entry.data, entry.size, entry.crc
        if entry.name in changed:
            data = changed[entry.name]
            size, crc = len(data), zlib.crc32(data)
            if entry.method == DEFLATED:
                data = _pack(data)
        if max(at, len(data), size) >= 0xFFFFFFFF:
            raise DocumentError("too-large", "the converted document needs ZIP64")
        # The fields that both headers have, from the version needed to the length of the name.
        common = b"".join(
            (
                _bytes(entry.needed, 2), _bytes(entry.flags & ~_DESCRIPTOR, 2), _bytes(entry.method, 2), entry.time,
                _bytes(crc, 4), _bytes(len(data), 4), _bytes(size, 4), _bytes(len(entry.raw_name), 2),
            )
        )
        central += (
            _CENTRAL, _bytes(entry.made, 2), common, bytes(6), entry.internal, entry.external, _bytes(at, 4),
            entry.raw_name,
        )
        out += (_LOCAL, common, bytes(2), entry.raw_name, data)
        at += 30 + len(entry.raw_name) + len(data)
    directory = b"".join(central)
    if at + len(directory) >= 0xFFFFFFFF:
        raise DocumentError("too-large", "the converted document needs ZIP64")
    count = _bytes(len(entries), 2)
    end = b"".join((_END, bytes(4), count, count, _bytes(len(directory), 4), _bytes(at, 4), bytes(2)))
    return b"".join((*out, directory, end))
