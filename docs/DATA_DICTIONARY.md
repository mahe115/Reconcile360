# Source to target dictionary

All scenarios are deterministic synthetic benchmarks. Parameters in src/fixtures.py define dev 500 seed 42, primary 500 seed 20260905, stress 500 seed 101, medium 2,000 seed 6001, holdout 2,000 seed 93017, large 10,000 seed 9041. Override --size and --seed. Profiles change scenario prevalence and collision density. The holdout uses an independent seed with the stress family. Unseen seeds share construction rules.

|Input|Warehouse object and row grain|Key and interpretation|
|---|---|---|
|All source CSVs|bronze.RawRecords per exported row|batch + filename stem + ordinal, JSON payload after CSV parsing|
|orders|gold.FactOrders per order|id, order_id, amount, customer, merchant, ordered_on, status, invoice, units and moved|
|gateway_ledger and secondary|silver.GatewayEvents per attempt or refund|id, order_key, txn, kind, status, channel, amount, origin and occurred|
|settlement_summary|gold.FactSettlements per settlement|id, UTR, gross, refund, fee, tax and net|
|bank_statement and unlinked|gold.FactBankTransactions per posting|id, UTR, posted and credit|
|settlement_detail and pricing_rules|bronze records and engine control inputs|deduplicate identical detail IDs before rollup, check fees by method|
|membership + verdicts|gold.FactReconciliation per engine case|outcome, category, reason, confidence, amount by disposition|
|claims|gold.Allocations per attributed event|unique event_key, settlement_key, decision_key|
|rule hits|gold.ExceptionCases per rule and source|department, severity, exposure, unallocated, state, owner, cause, notes, loss, recovered, timestamps|
|workflow|audit.ExceptionHistory per transition|case_key, actor, state, snapshot and timestamp|
|load metadata|audit.PipelineRuns per committed batch|digest, journal head, elapsed milliseconds and event count serve as watermark|
|data checks|audit.DataQualityResults per batch and source|received, accepted, repeats, rejected|
|failure|audit.FailedLoads and RejectedRecords per failed batch|reason, timestamp and failure ID. Batch quarantine, no partial rows.|

DimDate, DimCustomer, DimPaymentMethod, DimMerchant and DimDepartment are lookup tables. Pricing and commercial amounts use paise. Timestamps in source files are merchant-local naive ISO strings. Operational timestamps use UTC. Customer and merchant codes are simulated cohorts. Invoice and stock movement are scalar order attributes. Payments and refunds are filtered views over one event fact. Recovery is current state plus history, not a separate cash receipt journal.

## Extension methodology
Seed plus 811 shuffles payments. Each payment establishes an order and a random merchant from 12 and customer from a pool of half the requested volume. Eligible payments start delivered. Other attempts start pending. Fixed positions in each hundred inject extra captures, over-refunds, invalid references, missing invoices, fulfilment differences and cancellations. One pending order is promoted if needed for a missing-payment example. One extra wire is generated per batch. This intentionally simple pattern and the synthetic split by case limit generalization.

The matcher sees five operational engine files plus a column projection of answer_key_cases.csv containing only IDs. Truth and allocations are retained separately under data/<batch>/truth. Only scoring and verification use them. Independent extension labels cover 001–004, 007, 009–011. Delay flags are derived from chronology. The separate five-paise fault test covers REC-008. See baseline/DATA_FLOW.md for detailed original headers.
