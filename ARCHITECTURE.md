# Architecture and lineage

~~~mermaid
flowchart TD
  G[Seeded generators] --> S[Source CSV snapshots]
  G --> T[Isolated evaluation labels]
  S --> B[Bronze raw records]
  S --> N[Typed validation and case membership]
  N --> R[Verified engine]
  R --> J[JSONL decision journal]
  N --> E[Order and bank controls]
  R --> W[SQL transaction]
  B --> W
  E --> W
  W --> F[Silver events and gold facts]
  F --> V[Analytics views]
  F --> A[FastAPI review workflow]
  A --> H[Case history]
  V --> X[Excel and Power BI]
  F --> Q[Post-load validation]
  T --> Q
~~~

The Python adapter reads the same immutable source files as bronze. Validation starts before database staging. Only a successful transaction publishes raw rows, normalized events, decisions, links, quality totals, case records and the journal head together. A SHA-256 digest of filenames, contents and rule configuration guards replay. External journal files can survive failed transactions. Trust only a verified file with the committed head. This is a local integrity check, with no separate immutable trust anchor.

~~~mermaid
erDiagram
    PipelineRuns ||--o{ RawRecords : captures
    PipelineRuns ||--o{ DataQualityResults : measures
    PipelineRuns ||--o{ FactOrders : loads
    DimCustomer ||--o{ FactOrders : places
    DimMerchant ||--o{ FactOrders : fulfils
    DimDate ||--o{ FactOrders : dates
    FactOrders ||--o{ GatewayEvents : attempts
    DimPaymentMethod ||--o{ GatewayEvents : classifies
    GatewayEvents ||--o| Allocations : supports
    FactReconciliation ||--o{ Allocations : explains
    FactSettlements ||--o{ Allocations : groups
    FactSettlements o|..o{ FactBankTransactions : "batch and UTR"
    BusinessRules ||--o{ ExceptionCases : governs
    DimDepartment ||--o{ ExceptionCases : manages
    ExceptionCases ||--|{ ExceptionHistory : records
~~~

The dotted UTR match is logical. Missing and duplicate credits must remain representable. The event allocation key is unique. A refund can share a transaction reference with a payment. Never join facts on txn alone. Raw and event IDs are scoped to a batch. Case source_key is polymorphic because a finding can refer to an order, settlement, payment, bank row or verdict. The engine membership file is synthetic scaffolding. Real deployment would require a separately validated grouping service and authenticated user identities.

SQLAlchemy Core defines normalized tables in src/db.py. database/warehouse.sql creates the SQL Server read models and transactional department summary. src/validate.py checks facts, stored journal heads and labels after load. src/api.py manages the case state machine. Power BI uses import queries and a shared batch dimension. Excel consumes grouped SQL directly.
