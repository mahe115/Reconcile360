# Local measurements
i5-13450HX Windows x64, Python 3.13.11. Reconcile only, median of three runs. Denominator is gateway + deduplicated detail + summary, excluding bank, IO for export and scoring. Machine-readable times in summary.json. Short runs are noisy.

|Family|Events|Counted rows|Original rows/s|Corrected rows/s|
|---|---:|---:|---:|---:|
|dev|500|1040|62044|91087|
|primary|500|1047|104751|105362|
|stress|500|1058|83330|96460|
|large primary|2000|4172|73318|102722|

Sum of child elapsed measurements including tests and repeated exports 47.2932s original, 44.7171s corrected. Maximum sampled process-tree RSS 127549440 and 127250432 bytes (20 ms polling, may double count shared pages). No speedup inferred. Stress increases collision density, while large increases volume. In-memory matching and per-edge feasibility are scaling risks.
