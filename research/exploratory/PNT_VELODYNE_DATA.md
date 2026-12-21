# P2 · Sources, access and replay

These are three separate experiments. No time, orbit or trajectory
calibration is transported between them. Python 3.13, NumPy 2.3.3 and
SciPy 1.17.1 were used. Install `requirements-positioning.txt` from
the repository root. No network access is required for these checks.

```sh
python -m research.exploratory.pnt_velodyne
python -m research.exploratory.pnt_velodyne --audit
python -m research.exploratory.pnt_rubidium
python -m research.exploratory.pnt_rubidium --forward
python -m research.exploratory.pnt_rubidium --late
python -m pytest -q research/exploratory/tests/test_pnt_velodyne.py
```

The counter report is an aggregate. Its full replay requires the
provider CSV. The two other replays start from reduced measurements.
Raw builds below are separate and do not overwrite published evidence.

## NCLT raw 3D laser

Uses the [University of Michigan NCLT dataset](https://robots.engin.umich.edu/nclt/)
by Nicholas Carlevaris-Bianco, Arash K. Ushani and Ryan M. Eustice.
The original and adapted NCLT databases, including the
[derived records](results/pnt_velodyne_v1.json.gz) and
[results](results/pnt_velodyne_summary_v1.json), are available under
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), with
[DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) for individual
contents. This notice applies to NCLT-derived records. The project code
license is unchanged. See [earlier measurements](PNT_LIDAR_DATA.md).

```sh
python -m research.exploratory.pnt_velodyne_inputs ../velodyne.json.gz --workers 3
```

Allow 10 GiB of transfer and 512 MiB of temporary disk per worker.
We used five workers and two cached development prefixes. Rebuilds can
download all 20 directly. Each record identifies its session, URL,
ETag, SHA-256 of exactly bytes 0 through 536870911, attempts with
transport errors and status. Compare these digests before interpreting
rebuilds. Only a compressed **prefix** was requested. No whole-file
checksum or full gzip trailer is available. The parser reads complete
packets in the first member and omits the final partial sweep. Rejected
sessions and short prefixes retain all twelve scheduled slots.

Per [NCLT §7.3 and Table 4](https://robots.engin.umich.edu/nclt/nclt.pdf),
hits are 5 mm Cartesian counts with −100 m offset. Apply the fixed
sensor mount before fitting. Every path has 36 rows with columns

1. host time in microseconds relative to the window start,
2. three body translations in mm relative to the first sweep,
3. nine row-major attitude entries scaled by one million,
4. fit inlier count, translation strength and packet count.

Fit metrics on the first row are placeholders. Rejected paths may be
retained for diagnostics. Clock records contain host increment histograms
and durations of intact 100-link blocks, in microseconds. The full clock
audit covers all packets through the last requested sweep or prefix end,
including intervals between selected windows. The previous window and
grid files supply the old scores, endpoints and odometry. Quality tests
consult only the new scans. Cross-platform floating point differences
can affect ICP fits. Stored reduced paths are the numerical replay inputs.

## External clock station pair

Jan Kapłon, Adrian Kaczmarek, Iwona Kudłacik, Panagiotis Elias and
Andreas Karakonstantis, [LC-HERC2 v1](https://doi.org/10.5281/zenodo.19237676),
2026. Data licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Modifications include epoch selection, phase differencing, satellite
medians, station event checks and summaries in the
[first hour](results/pnt_rubidium_v1.json.gz),
[forward sample](results/pnt_rubidium_forward_v1.json.gz) and
[remaining 21 hours](results/pnt_rubidium_late_v1.json.gz).

```sh
python -m research.exploratory.pnt_rubidium --download ../upt
python -m research.exploratory.pnt_rubidium --rebuild ../upt --output ../hour1.json.gz
python -m research.exploratory.pnt_rubidium --forward --rebuild ../upt --output ../later.json.gz
python -m research.exploratory.pnt_rubidium --late --rebuild ../upt --output ../late.json.gz
```

The nested ZIP member offsets and lengths are for v1 only. Download
uses six byte ranges totalling about 300 MB, each verified against
the central-directory CRC before hashing. The outer ZIP is not fetched
in full. The pinned Hatanaka decoder reads each complete compact file.
Only selected epochs are parsed. Compare raw digests and decoded JSON.
The first-hour rows correspond to GPS seconds of day 1–3598, forward
rows to 3601–10798 and late rows to 10801–86398. For GPS then Galileo the three columns are the
number of common satellites, median UPT2 minus UPT1 phase increment
from t−1 to t, and median second difference centered at t. Both time
quantities are in ns equivalent. Null denotes insufficient support.
Event estimates list UPT1 then UPT2, each GPS then Galileo, with
satellite count, median station phase and code increments in ns
equivalent. These two medians use the same satellites per station.

## Independent PPS counter

Claire Dalmazzone et al., [study and experimental setup](https://arxiv.org/abs/2407.20825)
and [raw measurements with reader](https://indico.in2p3.fr/event/33794/).
Only [aggregate statistics](results/pnt_counter_v1.json) are included.
The module verifies the published CSV against the digest of our original
download. If absent, the file is downloaded from the authors (116 MB).

```sh
python -m research.exploratory.pnt_counter ../counter.csv --output ../counter-summary.json
```

Rows in order give elapsed counter seconds, counter phase in seconds,
elapsed Septentrio seconds and receiver phase in ns. Convert the second
row to ns. Round the receiver time axis to milliseconds to remove
microsecond numerical differences at matching boundaries. Each reporting
delay is a study assumption. The reported counts refer to 960 s targets,
not independent devices. The repeated estimates share much of their
fitting history. The supplied time axes were used without optimizing
offsets against the counter.
