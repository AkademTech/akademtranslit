# Security policy

## Supported versions

Fixes are released for the latest release only (the newest version on PyPI);
older versions are not patched — upgrade to the latest release.

| Version | Supported |
| --- | --- |
| 0.19.x | yes |
| 0.18.x and older | no |

## Reporting a vulnerability

Please report privately, not in a public issue:

- on GitHub, with **Report a vulnerability** on this repository's Security tab
  (private vulnerability reporting); or
- by email to contact@akademtech.org.

Include the version, the smallest input that shows the problem, and what you
expected to happen. We do not promise a response time.

## Scope

AkademTranslit is a pure-Python library with no dependencies. It opens no
network connections and stores no data: it takes a string and returns a
string, or, since 0.11.0, the bytes of a document and returns bytes. Reports
in scope are about the library itself, for example an input
that makes a function crash or take unreasonable time, or output that breaks a
documented guarantee in a way that can be abused (such as a mixed-script
string that `script_class` reports as single-script). How an application uses
the output is out of scope.

`convert_document`, `document_texts` and `replace_in_document` read files that
they do not trust, so these are in scope too: a document that raises anything but `DocumentError`, that is unpacked
past `max_unpacked`, that takes time out of proportion to its size, that
makes the library open a file, or whose text comes out as something else than
text (a tag, a formula, the end of a string); and `akademtranslit document`
writing any file but the `OUT` it is given. A document keeps its macros, its
links and the scripts of a page: the library does not judge whether they are
safe.
