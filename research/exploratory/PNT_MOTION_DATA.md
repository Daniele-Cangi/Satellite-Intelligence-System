# NCLT attribution and derived data

This PNT study uses the University of Michigan [North Campus Long-Term
Dataset](https://robots.engin.umich.edu/nclt/). Credit Nicholas
Carlevaris-Bianco, Arash K. Ushani and Ryan M. Eustice, *University of
Michigan North Campus Long-Term Vision and Lidar Dataset*, International
Journal of Robotics Research, 2016 ([paper](https://robots.engin.umich.edu/nclt/nclt.pdf)).
The original database is available under the [Open Database License
1.0](https://opendatacommons.org/licenses/odbl/1-0/) and individual database
contents under the [Database Contents License 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).

The adapted database in `results/pnt_motion_windows_v1.json.gz` and
`results/pnt_motion_summary_v1.json`, including the supplementary
`results/pnt_motion_grid_v1.json.gz` and `results/pnt_motion_joint_v1.json`,
is offered under the same ODbL 1.0,
with individual database contents under DbCL 1.0. This data notice applies
only to the NCLT-derived records. The project code license is unchanged.
Source archives remain at the provider. The derived records contain no
absolute receiver positions.

Each list item identifies one requested session, URL, archive hash and
terminal status. For a readable file, `first` is the integer UTIME
origin in **seconds**. Each subsequent row advances 15 s, including
unsupported rows. For each receiver the seven columns in metres are

1. target displacement magnitude, measured between nearest valid fixes
   at the endpoints (nearest record must itself be valid),
2. smaller reference magnitude at the target endpoint timestamps,
3. larger reference magnitude at those times,
4. smallest reference magnitude across the 3 × 3 timing offsets,
5. largest reference magnitude across those offsets,
6. largest supported target-only single-second step in the interior,
7. largest paired separation in the interior.

Null denotes missing support. Thresholds use the stored values rounded
to 0.0001 m for reproducibility only. This precision does not quantify
physical accuracy. Reference interpolation uses nearest points within
100 ms, with segments broken at reference gaps over 250 ms, and wheel
samples without a KVH tag within 100 ms are excluded. GPS tags use a
550 ms limit. Ties prefer the earlier tag. Duplicate timestamp groups
are removed. Backward samples are counted and sorted by stored time,
so a true clock reset could invalidate a session. No trajectory fitting
uses GPS data.

The supplementary reference grid stores six values per window. Each
pair gives minimum and maximum horizontal distance in metres, first
at the nominal integer host times, then for a common shift of ±1 s or
zero, finally for all nine endpoint combinations. No GPS fix times enter
these bounds.
