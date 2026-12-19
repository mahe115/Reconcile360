# Controls and exception policy

[config/rules.csv](config/rules.csv) defines IDs, category names, source, severity, threshold, department, SLA hours, actions and activation. Descriptions follow. Use a reviewed new rule version and fresh test store for changes. A modified rule file fails digest checks on old batches and mismatched definitions cannot silently replace existing rules. Thresholds are integer paise except REC-005 (calendar days) and REC-010 (units). Categorical and upstream rules do not use the numeric setting. Deactivating a rule affects the custom queue only.

|ID|Detection and amount|
|---|---|
|001|Multiple eligible captures exceeding order price. Flag only the excess. Exact split tender is valid.|
|002|Sum processed refunds less eligible captures above tolerance. Partial or multiple refunds within capture are valid.|
|003|Delivered, no captured or processed payment. Flag order amount. Pending orders excluded.|
|004|Delivered without invoice ID. Investigate documents, zero estimated loss.|
|005|Linked payment to settlement beyond four calendar days. No automatic loss.|
|006|Engine fee or tax difference from method basis points, sequential half-up.|
|007|Blank supplemental transaction reference. Malformed primary keys fail ingestion.|
|008|Single UTR credit differs from summary beyond tolerance. Absolute difference only.|
|009|Unlinked credit held as unallocated.|
|010|Delivered units differ from dispatch beyond quantity tolerance. No unit costs assumed.|
|011|Cancelled order with remaining paid balance.|
|012–013|Missing or repeated UTR credits. Engine values missing net or absolute surplus.|
|014|Eligible event with no settlement in its case.|
|015|Refund attribution uncertain. Hold full unresolved line value for review.|

Use exact integer currency units. A nonzero tolerance in a custom check does not authorize a new engine allocation. Nine upstream gates enforce refund viability and uniqueness within 0–4 days. One-to-many order payments and many-to-one settlement allocations have different grains. A fee finding suppresses derived tax duplication. Intake is for generated INR records only. Rules may overlap economically. Reconcile open balance before reporting confirmed loss. No externally sourced account or inventory data.
