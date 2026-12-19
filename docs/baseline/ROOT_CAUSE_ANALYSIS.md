# Root causes and boundaries
B01. CSV parsing tolerates extra fields and supplies None for missing trailing cells. Field lookup can hide both and duplicate headers. Repeated detail IDs were collapsed without comparing payloads. Tariffs had no collision guard. Validate before projecting or grouping.

B02. Detail accounting recomputes fee from detail gross and checks bank net against summary. Neither equation detects a changed gateway amount. ExactJoinPass trusted a foreign key alone. Validate ledger-backed lines before the first claim. This leaves signed refund parsing and deliberately anonymized lines intact.

B03. The controller iterates only listed cases. An omitted case disappears, and an alien settlement can sit outside the rollup. Compare complete membership and unique counts before verdicts. This guards the supplied partition contract, without deriving partitions for new data.

B04. Opening an existing CSV in write mode truncated the prior generation before the iterator finished. Interrupted writes must leave the old file readable. A temporary sibling is closed first so Windows can replace the destination. Publication is atomic per output file only. A stopped multi-file job still requires rerunning the whole job into a fresh directory.
