# NCLT planar laser experiment · Data and replay

Uses the [University of Michigan NCLT dataset](https://robots.engin.umich.edu/nclt/)
by Nicholas Carlevaris-Bianco, Arash K. Ushani and Ryan M. Eustice.
The original and adapted databases, including
[laser paths](results/pnt_lidar_paths_v1.json.gz),
[last-session prefix](results/pnt_lidar_prefix_v1.json.gz) and
[results](results/pnt_lidar_summary_v1.json), are available under
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Individual database contents are available under
[DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).
The notice covers only NCLT-derived data. See also the earlier
[motion inputs](PNT_MOTION_DATA.md). The code license is unchanged.

## Offline

From the repository root, with Python 3.13 and the versions in
`requirements-positioning.txt`, run

```sh
python -m research.exploratory.pnt_lidar
python -m pytest research/exploratory/tests/test_pnt_lidar.py -q
```

This replays the reference screens, antenna transforms, time shifts,
outcomes, comparisons and exclusions. Scan matching, raw GPS association
and gyro residuals require the source archives. To rebuild those inputs
in a separate environment with NumPy 2.3.3 and Numba 0.63.1, run

```sh
python -m research.exploratory.pnt_motion_archives ../nclt
python -m research.exploratory.pnt_motion_archives ../nclt --hokuyo
python -m research.exploratory.pnt_lidar_inputs ../nclt ../rebuilt.json.gz
python -m research.exploratory.pnt_lidar_inputs ../nclt ../prefix.json.gz --prefix-only
```

Use a fresh cache. Compare the day, URL and SHA-256 values with the
published records before interpreting a new run. Compare decoded JSON,
not compression bytes. The cached sensor archives must match the earlier
study. Each laser download has its own receipt. Changes to a provider
archive or a floating-point implementation can change the reconstruction.
The JIT accelerates raw rebuilds only. No raw scans or absolute positions
are redistributed here.

The final command rebuilds one supplemental record only. Replay that
post hoc sensitivity with `python -m research.exploratory.pnt_lidar --prefix`.
The original rejection remains the default. The prefix flag is restricted
to the observed SHA-256 and exact member length of 2013-04-05.

## Measurement conventions

The [dataset paper](https://robots.engin.umich.edu/nclt/nclt.pdf)
describes the horizontal 30 m Hokuyo, the relative time system and
mounting transforms (Table 4). For timestamp width we follow the
[provider reader](https://s3.us-east-2.amazonaws.com/nclt.perl.engin.umich.edu/python/read_hokuyo_30m.py)
and [ROS converter](https://s3.us-east-2.amazonaws.com/nclt.perl.engin.umich.edu/python/hokuyo_30m_to_rosbag.py)
over the four-byte description in §7.4. The record is 2,170 bytes,
little-endian uint64 UTIME in microseconds followed by 1,081 uint16
ranges (0.005 m per count, subtract 100 m). Beam angles run from
−135° to 135° every 0.25°. We use 0.45–29.9 m. We ignore the 4 m device.

In each session the first start time is `first` in integer host seconds.
The three lists below advance every 15 s, including failures.

* `paths` contains 71 samples per complete interval. A null path means
  missing coverage. Columns are microseconds relative to start, x and y
  in mm, accumulated yaw in mrad, inlier count and translation strength
  multiplied by 100. Pose starts at the first scan, approximately 2 s
  before the interval. The first quality fields are placeholders.
  Invalid or weak links invalidate the entire reference. Coordinates of
  rejected paths must not be used as measurements.
* `receivers` contains two pairs of endpoint times (Garmin and NovAtel,
  microseconds relative to start), then the old and new associations.
  Each association gives nine absolute tag gaps in microseconds, then
  the maximum of individual steps and the maximum receiver separation,
  in metres to four decimals. Null means missing or insufficient support.
  Endpoint displacement magnitudes are read from the previous windows.
* `turns` contains one row per eligible laser turn. Columns are absolute
  unsigned-turn differences in microradians for KVH time minus laser time
  from −500 to +500 ms inclusive, spaced 25 ms apart. Only strict paths
  enter the reported profiles. Median loss is computed over turns.

Summary fields `old_skew`, `new_skew` and `bracket` use microseconds.
The last measures distance to the nearest retained scan at a valid GPS
endpoint, before linear interpolation. `errors` gives absolute differences
in metres from the older reference midpoint. The four counts of usable
or rejected full paths plus `gap` partition each roster. Score coverage
counts overlap these path categories. `relaxed` in counts denotes extra
paths only. The relaxed analysis includes strict paths too. `matched`
is the retrospective control threshold, tie weight and expected positives.
A null threshold or count is unavailable, not zero.
