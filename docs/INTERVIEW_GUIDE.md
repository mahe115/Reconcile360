# Interview guide

## A 60-second walkthrough

I built a synthetic revenue assurance workflow to connect SQL, reconciliation and BI. A payment confirmation alone does not show that settlement reached the bank. I first reproduced an MIT-licensed Python engine, then found cases where malformed exports could be trusted and added validation and regression tests. My extension stores batch evidence in SQL Server, adds commercial checks and supports investigation through a local API. The Excel summary reconciles to SQL. I refreshed Power BI Desktop directly from the synthetic SQL warehouse. All 217 comparisons matched SQL across individual batches, exposure rankings and overall pipeline results. I tested six roles and confirmed that each saw only cases belonging to its department and shared batch metadata.

## Demonstration sequence

1. Open the Excel pack. Change department and compare the selector with the pivot. Show why suspected exposure, unattributed refunds, loss and recovery are separate.
2. In database/analysis.sql choose settlement differences. Explain the grouped UTR join. Show a payment with multiple refunds and why joining raw refunds to all settlement lines inflates gross.
3. Pick a case ID from the API. Read its source reference, action in analytics.Operations and transition history. Demonstrate resolution using tests/test_platform.py rather than making up outcomes in the management pack.
4. Show docs/warehouse_results.json and the original vs corrected test runs. Explain what the synthetic score cannot prove. Walk through the Power BI source project and remaining checks candidly.

## Questions to expect

**What did you implement personally?** The upstream team wrote synthesis, deterministic matching, audit and the shared scorer. My contributions include acceptance evidence, malformed-export guards, atomic report replacement, the commercial extensions, SQL persistence, business rules, API, model definitions and SQL-to-Excel validation. The repository contains a reviewable patch and separate implementation.

**What goes wrong with an exact ID?** Two systems may agree on the key and disagree on amount or currency. A balanced summary can still be wrong relative to the ledger. The new check compares signed values, type, single consumption and currency before claims.

**Why leave some refunds unallocated?** Several events may fit the same amount and timing. The solver restricts feasible pairings by lineage and maximum matching size. If multiple candidates survive, review is safer. On primary data, 94/100 correct cases includes correct refusals. Do not call that a 94% payment match rate.

**Why integer paise?** The engine applies basis-point percentages with explicit half-up rounding. For example, 12,345 paise at 200 bps becomes 247 paise fee. GST of 18% on that fee rounds to 44 paise. Net is 12,054 paise. SQL stores whole units in BIGINT and the presentation layer divides by 100.

**How is double counting prevented?** A unique allocation key stops a second event attribution. UTR credits roll up before joining to a settlement. Orders, events and findings have separate grains. A sum of rule exposures may still overlap economically, so no such total is called a booked loss.

**How do you recover from a crash?** A batch digest and unique batch key protect replays. The transaction commits only after validation. A failed load rolls back its facts, writes rejection evidence separately and can be retried. Journal files outside SQL are trusted only if their head matches the stored one. The queue exporter closes a temporary sibling before replacing the prior file.

**How does Power BI filter the facts?** Batches is the one side of six relationships. Measures calculate in batch filter context. DIVIDE avoids a bogus rate on empty data. Failures uses TREATAS because a failed-only batch need not exist in the successful dimension. SQL source keys were checked, and the open model was checked for active relationships in Desktop.

**Which optimization did you measure?** I compared LEFT on an ISO deadline with a half-open range using identical state and department predicates and a composite index. Both plans used seeks. The timing difference on this small dataset is not a production forecast.

**What would you change first in production?** Derive case membership from independently validated operational links. Add typed UTC timestamps and merchant calendars, rule versioning, a governed identity provider, reviewer separation, row-level security and an external audit anchor. Benchmark skewed high-collision batches and test with authorized, de-identified exports before claiming transferability.
