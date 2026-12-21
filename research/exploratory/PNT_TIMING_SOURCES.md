# P2 · Which public local challenges have independent time?

**Metadata and documentation review, 21 December 2026.** A timestamp is
useful only for the quantity its clock actually measures. We distinguish
a relative sample index independent of the victim's navigation solution,
an external clock controlling experiment equipment, and a bounded
association between a recorded receiver measurement and an independent
time scale. Only the last supports an absolute receiver time comparison.
The [recording requirements](PNT_P2_RECORDING_DECISION.md) also call for
simultaneous external references and documented benign periods for a
network claim. No new attack was generated, no traffic payload was used
and no contact with dataset authors was made.

## New leads

**GPS-SpoofIQ v2** — [Science Data Bank, Hao et al.](https://doi.org/10.57760/sciencedb.012tr)
([record](https://www.scidb.cn/en/detail?dataSetId=8529647a398947e5b5072840d9a83eee)).
The record describes seven measured wired cases including a timing case,
with simultaneous affected and clean RF channels, and seven simulations.
This could support a sample-aligned comparison independent of the affected
receiver solution. A shared digitizer is not itself UTC traceability.
Navigation and tracking products are listed. The catalogue displayed an
embargo until **20 September 2027** despite the public description.
No archive was acquired. The record lists these small products, with
publisher checksums, for later identification.

| Listed file | Published MD5 |
|---|---|
| GPS-SpoofIQ_channel_references.zip | `6c1ac1c8efe2bf845abd093068cf41f1` |
| GPS-SpoofIQ_receiver_products.zip | `e86663a5d7d9b4586f4a2a2a18be604c` |
| GPS-SpoofIQ_validation_materials.zip | `0d5daab5ec412bfa3838243e70c72a7a` |

Before use verify measured versus simulated provenance, continuity and
relative channel delay, the time origin and any independent reference
log. A clean branch of the same acquisition is one local control, not
two geographically separate receivers. No threshold or time budget was
fitted to this candidate.

**Karlsruhe hardware lab** — Clemens Fruböse, KIT, 2026.
The [spoofing](https://doi.org/10.35097/8k5cjmx5mqrq61qk) and
[jamming](https://doi.org/10.35097/2en2xs4njx2ecbru) records (CC BY-NC 4.0)
are complementary to the [hardware study](https://publikationen.bibliothek.kit.edu/en/1000196094).
The public descriptions concern downstream timing and measurement
traffic in a laboratory. We read both one-page data guides and checked
their bytes against the repository file checksums. No data are redistributed.

| Guide | Bytes | SHA-256 of downloaded guide |
|---|---:|---|
| [Spoofing](https://radar.kit.edu/radar/en/file/2yhq2m5jrb000zh3.ReadMe_spoofing.pdf) | 27,214 | `e602e23c859db74490a30d41793b8f6eb33e672c60783cb7475bfee516e61a25` |
| [Jamming](https://radar.kit.edu/radar/en/file/6a4ryfvcxng8x2j8.ReadMe_jamming.pdf) | 25,781 | `71af1282bbfb3a37280d9f1db5db250e290f6f95ce933be58ab45924696cb88d` |

The guides describe a dedicated synchronized capture card and subsequent
format conversion. Neither guide identifies an independent clock chain
for that card, its holdover uncertainty, or the association from capture
time back to each GNSS observation. The article abstract does not resolve
this. Full article access was unavailable. Capture time may support a
separate downstream continuity question. It is premature to infer
receiver UTC error or independent attack boundaries.

## Rechecked references

**FGI-SpoofRepo** — [Fairdata](https://doi.org/10.23729/7a648509-2ca8-4a7d-8223-0b429182f857).
The [publication](https://doi.org/10.1007/s10291-024-01719-2) identifies
a separate PolaRx5T timing receiver providing 1 PPS and 10 MHz to the
experiment's generation equipment. This is stronger source documentation
than an unexplained PPS flag. The [public file inventory](https://metax.fairdata.fi/v3/datasets/367379a8-7d78-4b08-91f0-8027ce7a621b/files?limit=200)
lists eight .dat files totalling 127,238,012,928 bytes across four cases,
without a separate file for the acquisition clock association. We did not
infer a bounded sample-to-UTC mapping from generator discipline or inspect
the signal payloads. This source is distinct from the
[FGI JammerTest 2025 recording](PNT_JAMMERTEST_2025_CLOCK_SOURCE.md).

**Other exclusions.** The [UAV GPS study](https://github.com/anthony-finn/UAV-GPS-Spoofing-Dataset)
uses software-in-the-loop simulation. The [synchrophasor data study](https://www.nature.com/articles/s41597-026-07178-3)
describes modification of the time service rather than a local GNSS RF
challenge. The [Baltic field paper](https://doi.org/10.1007/s10291-026-02061-5)
does not provide an accompanying measurement archive in its data availability
section. None can be counted as a new independent physical validation here.

**Decision.** Keep GPS-SpoofIQ as a candidate for *relative* time after
release, and KIT as a candidate for downstream time transfer if the
capture clock provenance can be established. No inspected record yet
supplies a verified local challenge, uncertainty-bounded independent
receiver acquisition times and simultaneous geographic controls together.
The [background stability results](PNT_ALARM_STABILITY.md) remain separate.
