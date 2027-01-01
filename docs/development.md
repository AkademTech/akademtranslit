# Development, golden vectors and releases

- [Set up and test](#set-up-and-test)
- [Golden vectors](#golden-vectors)
- [Release files](#release-files)
- [Versioning](#versioning)

## Set up and test

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[test]"
.venv/bin/python -m pytest
```

Or with [uv](https://docs.astral.sh/uv/): `uv run --with pytest -- python -m
pytest`.

The suite covers the alphabet letter by letter in both directions, the context
rules, the round-trip tiers of [limits.md](limits.md#guarantees-and-their-limits), casing (including ALL-CAPS, where `ШОШИМОВА`
must give `ŞOŞIMOVA` and not `Şoşimova`, and `OʻZBEKISTON` must give
`ЎЗБЕКИСТОН`; and case per letter unit, where `MChJ` must give `MÇJ`), the
cross-script normalization contract, sorting, and the golden vectors. The
examples in the README, in the pages of `docs/` and in the docstrings run as tests.
`tests/test_regressions.py` and the `tests/test_changes_*.py` of each release
pin every behaviour change since 0.1.0 (see [CHANGELOG.md](../CHANGELOG.md));
the other files of `tests/` are each about one part of the library, and
[architecture.md](architecture.md) says which.

How the package is put together: [architecture.md](architecture.md).

## Golden vectors

`golden/` holds the library's output, sealed:

- `inputs.json` — the inputs: every letter of the three alphabets, the context
  rules, every apostrophe form, mixed content, ecosystem traps. Append-only: an
  `id` never changes and is never reused.
- `tag-inputs.json` — language tags: every accepted form and the ways a tag
  can be wrong. Append-only, like `inputs.json`.
- `golden-<version>.json` — for that release: the output of each public text
  function on every input (`convert` for all nine source and target pairs),
  of `script_for_tag` and `tag_for_script` on every tag, and, from 0.3.0,
  `RULES_VERSION`; from 0.8.0 also `convert` with `fold=True`,
  `russian_spans`, and `convert_detailed` in short (the result of each
  record, and the confidence and reasons of those with a reason); from
  0.9.0 also `convert` with `dates=False`; from 0.12.0 also `convert_name`
  to each of the three orthographies; from 0.13.0 also `hyphenate`; from 0.18.0 also
  `mend`.
- `SHA256SUMS` — the hashes of those files.

Check them with:

```bash
cd golden
shasum -a 256 -c SHA256SUMS    # or: sha256sum -c SHA256SUMS
```

The files are the shared reference for code that switches to this library and
for the ports to other languages (JavaScript, PHP): a port is correct when it
reproduces `golden-<version>.json` byte for byte. `python tools/golden.py
--check` regenerates the file from the source and compares;
`python tools/golden.py --diff OLD NEW` lists every output that changed between
two releases.

`cldr/` holds the data for a Unicode CLDR proposal for the 2026 orthography:
transform rules, collation tailorings and exemplar characters, with tests
checked against ICU and against these golden vectors. See
[cldr/README.md](../cldr/README.md).

## Release files

A GitHub release has, besides the wheel and the sdist:

- `inputs.json` and `golden-<version>.json`, the golden vectors of the
  release, and `SHA256SUMS`, the hashes of the golden files;
- from 0.15.0, `akademtranslit-<version>.tgz`, the JavaScript port (`js/` without
  its tests);
- from 0.3.1, `SHA256SUMS-dist`, the hashes of the packages: the wheel, the sdist
  and the `.tgz`.

To check them, in the folder with the downloaded files:

```bash
shasum -a 256 -c SHA256SUMS-dist
shasum -a 256 -c --ignore-missing SHA256SUMS
```

`SHA256SUMS` lists every golden file in the repository, and a release has only
two of them, so `--ignore-missing` skips the others.

From 0.3.1 the wheel is built with `SOURCE_DATE_EPOCH` set to the time of the
tagged commit. To build it again, in a clone of the repository:

```bash
git checkout v0.3.1
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct v0.3.1) uv build --wheel
```

Then compare the SHA-256 of the wheel in `dist/` with `SHA256SUMS-dist`.

## Versioning

[Semantic versioning](https://semver.org). The output of `normalize()` never
changes in a patch release (0.y.Z): search indexes are built on it. Every
change to any output is listed in [CHANGELOG.md](../CHANGELOG.md) with its golden
diff. The commands, options, exit codes and output formats of the command
line fall under semantic versioning too, and every change to them is listed
in the changelog.
