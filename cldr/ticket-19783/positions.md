# CLDR-19783: positions on the transforms, `uz_Latn_UZ_2026`, and ICU fallback

Draft of 23 December 2026 (for the ticket comment of 24 December). AKADEMTECH LLC, Tashkent.

## Sources

| source | version |
| --- | --- |
| CLDR | `unicode-org/cldr` `main` at `4a097b0` (15 December 2026) |
| ICU | `unicode-org/icu` `main` at `3c0552e` (17 December 2026) |
| ICU libraries measured | ICU4J 79.1; ICU4C 74.2 |

## 1. Name of the new transforms

The new files follow the pattern of `uz_Cyrl-uz_Latn.xml`: file name `source-target`, with the aliases in the BCP 47 `-t-` form.

| file | source → target | alias | backwardAlias |
| --- | --- | --- | --- |
| `transforms/uz_Latn_1995-uz_Latn_2026.xml` | `uz_Latn_1995` → `uz_Latn_2026` | `uz-Latn-2026-t-uz-latn-1995` | `uz-Latn-1995-t-uz-latn-2026` |
| `transforms/uz_Cyrl-uz_Latn_2026.xml` | `uz_Cyrl` → `uz_Latn_2026` | `uz-Latn-2026-t-uz-cyrl` | `uz-Cyrl-t-uz-latn-2026` |

Both directions are in each file. The names use the IANA variants `1995` and `2026`, registered on 18 November 2026; "1996" in the work list is a slip for 1995. The test files follow the `target-t-source.txt` naming of `testData/transforms/`.

These are the same names, byte for byte the same files, as in akademtranslit's `cldr/transforms/`.

## 2. `uz_Cyrl-uz_Latn.xml`

We propose to keep its output as it is: the 1995 orthography. It has users today (`uz-Latn-t-uz-cyrl` in ICU), and moving it to 2026 would change their results without notice. Text in 2026 comes from the new `uz_Cyrl-uz_Latn_2026`.

Its six defects are a separate matter, CLDR-19945. The fixed file still writes 1995.

Part (g) is therefore empty in this ticket. Once `uz` is 2026, the label `uz_Latn` on this transform no longer says which orthography it writes. If the TC wants the label to say it, a second alias `uz-Latn-1995-t-uz-cyrl` can be added, with the output unchanged. When common use follows the law (in force 22 April 2027), whether `uz_Latn` should then mean 2026 is a question for a later ticket.

## 3. `Uzbek-Latin-BGN.xml`

This file is the "BGN/PCGN 1979 System", and it does not follow either Uzbek orthography: it writes `ў` as `ŭ`, `ғ` as `gh`, `х` as `kh` and `в` as `w`. The 2026 law does not touch it, and we propose no change.

A separate matter: BGN/PCGN have replaced the 1979 system. Their "BGN/PCGN 2000 Agreement" table of correspondences maps Uzbek Cyrillic to the Roman alphabet Uzbekistan adopted in 1995 (`ў` → `o‘`, `ғ` → `g‘`), and states that it supersedes the 1979 system. PCGN published an updated version in November 2022. Bringing CLDR's BGN transform up to that table, or to a 2026 version if BGN/PCGN make one, is a separate ticket.

Sources:
- NGA GEOnet Names Server (BGN), [Table of Correspondences for Uzbek, BGN/PCGN 2000 Agreement](https://geonames.nga.mil/geonames/GNSSearch/GNSDocs/romanization/TABLE_OF_CORRESPONDENCES_FOR_UZBEK.pdf);
- PCGN, [Romanisation systems](https://www.gov.uk/government/publications/romanisation-systems): "Uzbek: table of correspondences (updated November 2022)".

## 4. `uz_Latn_UZ_2026.xml` (part i)

The file makes no difference to the data. With `uz` in 2026, every request with `2026` falls back to `uz` and gets the 2026 values without it.

Measured in ICU4C 74.2 with test bundles (genrb) — part (a) and part (i) present:

| requested | ICU ID | bundle reached | data |
| --- | --- | --- | --- |
| `uz-Latn-UZ-2026` | `uz_Latn_UZ_2026` | `uz_Latn_UZ_2026` | 2026 (from `uz`) |
| `uz-2026` | `uz__2026` | `uz` | 2026 |
| `uz-Latn-2026` | `uz_Latn__2026` | `uz_Latn` | 2026 |
| `uz-UZ-2026` | `uz_UZ_2026` | `uz_Latn` | 2026 |
| `uz-Latn-UZ-1995` | `uz_Latn_UZ_1995` | `uz_Latn_UZ_1995` | 1995 |
| `uz` | `uz` | `uz` | 2026 |

Its only effect is that `uz_Latn_UZ_2026` is listed among the available locales, for applications that offer users a list.

Our view: it is optional, and it can be left out of v50. If it goes in, it needs no coverage line: `coverageLevels.txt` lists no locale with a variant (`ca_ES_VALENCIA` and `en_US_POSIX` are not in it), and `uz` stays `modern`.

## 5. ICU and the Valencia comparison

**Valencia data.** CLDR has `common/main/ca_ES_VALENCIA.xml` with 220 values, all `draft="unconfirmed"`. ICU main has no `icu4c/source/data/locales/ca_ES_VALENCIA.txt`.

The CLDR-to-ICU converter keeps values from `contributed` up: `tools/cldr/cldr-to-icu/src/main/java/org/unicode/icu/tool/cldrtoicu/IcuConverterConfig.java` sets `minimumDraftStatus = CldrDraftStatus.CONTRIBUTED`. So nothing of the Valencia file reaches ICU.

**Variant locales in ICU.** The only variant locales in ICU main are:
- `en_US_POSIX`;
- `ja_JP_TRADITIONAL`;
- `th_TH_TRADITIONAL`;
- `no_NO_NY`, a legacy alias to `nn_NO`.

**Where the Valencia tags land.** Both ICU4J 79.1 and ICU4C 74.2 give the same result:

| requested | bundle reached |
| --- | --- |
| `ca-valencia` | `ca` |
| `ca-ES-valencia` | `ca_ES` |
| `ca-Latn-ES-valencia` | `ca_ES` |

**`uz_Latn_UZ_1995` is different.** It is a copy of `uz.xml`, whose values are 6,201 `approved` and 15 `contributed`, so all of it passes the draft filter. ICU's `tools/cldr/cldr-to-icu/config.xml` lists `uz`. Its rule is that "All region and variant subtags are added for any base language", so `uz_Latn_UZ_1995` would be built into ICU with no change to the ICU configuration.

**Fallback.** With part (a), measured in ICU4C 74.2 with test bundles:
- The full tag `uz-Latn-UZ-1995` reaches the 1995 data.
- The shorter tags `uz-1995`, `uz-Latn-1995` and `uz-UZ-1995` fall back by truncation to `uz` or `uz_Latn`, which is 2026 data.
- `addLikelySubtags` maps all three to `uz_Latn_UZ_1995`, so an application that maximizes the tag first gets 1995.
- `LocaleMatcher`, with `uz` and `uz_Latn_UZ_1995` supported, gives `uz_Latn_UZ_1995` for `uz-Latn-1995`, but `uz` for `uz-1995` and `uz-UZ-1995`.

Importing the IANA subtags (CLDR-19964) makes the tags valid, but it does not change this fallback.

If ICU wants the short tags to reach the 1995 data, that is an ICU decision. It could be a forced alias, as `config.xml` does for `no_NO_NY`, or maximizing before lookup. We think it belongs in a separate ICU ticket.

## 6. `annotationsDerived/uz.xml`

Not edited by hand and not in the parts. We have not run CLDR's generator for it. That would only give the reviewers a preview of what the script makes from part (d).
