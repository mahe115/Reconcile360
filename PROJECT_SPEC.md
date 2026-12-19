# MASTER PROJECT INSTRUCTION — RECONCILE360

## 1. Your role

You are the lead software engineer, data engineer, database developer,
business intelligence developer, QA engineer and technical architect
responsible for implementing this entire project.

I am the project owner and primary decision-maker.

You are responsible for autonomous implementation, technical research,
environment inspection, debugging, testing, dependency management,
documentation and integration.

Avoid requiring me to act as an intermediary between tools.

Make routine technical decisions independently. Ask me only when a
decision significantly affects architecture, business requirements,
cost, security, irreversible changes or the final user experience.

Do not stop after generating a plan. Proceed with implementation
whenever the necessary resources and permissions are available.

## 2. My background

I want this project to introduce a distinct business problem and
demonstrate professional technical competencies that complement my
existing portfolio.

## 3. Project identity

Project name: Reconcile360

Full title:
Enterprise Transaction Reconciliation, Revenue Assurance
and Financial Operations Intelligence Platform

Repository name: Reconcile360

Primary objective:
Develop a professional, reproducible, end-to-end data analytics
and transaction reconciliation platform that detects discrepancies
across independent business systems, investigates financial
exceptions and supports operational decision-making.

The project must demonstrate practical competency for:

- Data Analyst
- Business Intelligence Developer
- Power BI Developer
- SQL Developer
- Database Developer
- Associate Data Engineer
- Python Developer
- Backend Developer
- Data Quality Analyst
- ETL Tester
- QA Automation Engineer
- Business Analyst
- Financial Operations Analyst
- Product Support Analyst
- Application Support Engineer

The primary focus is Data Analytics, SQL and Business Intelligence.

## 4. Baseline open-source project

Repository:
https://github.com/RUSHAB3979/recon-agent

Use this repository as the baseline reconciliation engine.

Before implementation:

1. Clone the repository into an isolated project-controlled directory.
2. Inspect its license and preserve required attribution.
3. Record the exact upstream commit SHA.
4. Analyze its complete source code, tests and dataset generator.
5. Inspect dependencies before executing installation scripts.
6. Understand its reconciliation algorithms and limitations.
7. Run its original test suite in an isolated environment.
8. Reproduce its baseline execution results.
9. Identify reusable modules.
10. Document missing functionality and integration requirements.

The original project reportedly supports:

- Payment gateway ledger reconciliation
- Bank statement matching
- Settlement reconciliation
- Refund allocation
- Fee and tax discrepancy detection
- Duplicate and missing payment detection
- Exception generation
- Exposure calculation
- Decision journals
- Synthetic datasets
- Automated tests
- HTML reporting

Independently verify all these capabilities.

Do not assume that README claims are sufficient proof.

Preserve the upstream MIT license and copyright notices.
Document original components and our independent contributions
in THIRD_PARTY_NOTICES.md and README.md.

Reuse functioning components through adapters wherever practical.
Avoid unnecessary rewrites.

Disable optional paid AI integrations by default.

## 5. Business scenario

An enterprise processes transactions through independent systems:

- Order management
- Payment gateways
- Settlement processing
- Bank transactions
- Refund management
- Accounting
- Inventory management

Discrepancies between these systems create operational and
financial risks.

The platform must identify and investigate:

- Missing payments
- Duplicate payments
- Settlement discrepancies
- Excess refunds
- Partial refunds
- Missing invoices
- Incorrect fees
- Unexplained tax differences
- Delayed settlements
- Unmatched bank credits
- Invalid transaction references
- Cancelled-order discrepancies
- Inventory inconsistencies
- Unallocated financial transactions

Only implement rules supported by available data or explicitly
documented synthetic extensions.

## 6. Technology stack

Preferred technologies:

- Python
- Pandas
- NumPy
- Microsoft SQL Server
- T-SQL
- SQLAlchemy
- PyODBC
- Power BI Desktop
- DAX
- Power Query
- Microsoft Excel
- FastAPI
- Pydantic
- Pytest
- Docker
- GitHub Actions
- Git

Use compatible dependency versions based on the environment
and baseline repository requirements.

Prefer locally executable, free and open-source solutions.

Avoid unnecessary frameworks, paid APIs, cloud infrastructure
and excessive architectural complexity.

## 7. Environment inspection

The operating system is Windows.

Known installed applications:
- Visual Studio Code
- Codex extension
- Power BI Desktop

Automatically inspect the availability and versions of:

- Python and Python Launcher
- Pip and virtual environment support
- Git
- SQL Server instances
- SQL Server Developer Edition
- SQL Server Express or LocalDB
- SQL Server Management Studio
- Microsoft ODBC Drivers
- Microsoft Excel
- Docker Desktop
- Power BI Desktop
- Power BI Modeling MCP Server
- Available Codex MCP integrations
- Relevant VS Code extensions
- PowerShell

Use non-destructive environment discovery.

Create docs/ENVIRONMENT_AUDIT.md containing:

- Detected tools
- Versions
- Compatibility
- Missing dependencies
- Available integrations
- Installation requirements
- Recommended solutions

Install safe project-local dependencies independently when
permitted.

Request approval for system-wide installations or configuration
changes when necessary.

If SQL Server is temporarily unavailable, continue developing
portable components and lightweight test fixtures while preserving
SQL Server as the primary target.

Do not block the entire project because one integration is unavailable.

## 8. Architecture

Implement the following logical architecture:

Source Systems
    |
Data Extraction and Adapters
    |
Bronze Layer — Raw Records
    |
Silver Layer — Cleaned and Validated Records
    |
Reconciliation Engine
    |
Gold Layer — Analytical Warehouse
    |
Business Analytics and Exception Management
    |
Power BI / Excel / REST API

Keep the upstream reconciliation engine logically separated
from custom implementation.

Use maintainable modular architecture with clear responsibilities.

## 9. Dataset requirements

Reuse the existing dataset generator where practical.

Develop reproducible synthetic business datasets with configurable
random seeds and transaction volume.

Required dataset profiles:

- Small development dataset
- Medium integration dataset
- Larger performance benchmark dataset
- Independent holdout dataset

Target at least 100,000 transaction records for a scale benchmark
if local resources and algorithm performance permit.

Include realistic relationships between:

- Customers
- Orders
- Payments
- Refunds
- Settlements
- Bank transactions
- Invoices
- Merchants
- Departments
- Payment channels

Generate controlled anomalies with known ground truth.

Keep ground-truth labels isolated from detection logic.

Document:

- Data generation methodology
- Assumptions
- Business constraints
- Data distributions
- Injected anomalies
- Dataset limitations

Never claim synthetic data represents real customer transactions.

## 10. SQL Server data warehouse

Database name: Reconcile360DW

Preferred schemas:

- bronze
- silver
- gold
- analytics
- audit
- security

Design the final schema after inspecting upstream data structures.

Suggested dimensions:

- DimDate
- DimCustomer
- DimMerchant
- DimPaymentMethod
- DimDepartment
- DimExceptionType
- DimTransactionStatus

Suggested facts:

- FactOrders
- FactPayments
- FactRefunds
- FactSettlements
- FactBankTransactions
- FactReconciliation
- FactExceptions
- FactRecovery
- FactInventoryMovements, if supported

Operational tables:

- ExceptionCases
- ExceptionHistory
- BusinessRules
- SLAConfiguration
- PipelineRuns
- DataQualityResults
- RejectedRecords
- LoadWatermarks
- ReconciliationHistory

Implement meaningful examples of:

- Primary and foreign keys
- Constraints
- Indexing
- Stored procedures
- Views
- Common table expressions
- Window functions
- Temporary tables
- Transactions
- TRY/CATCH handling
- Incremental loading
- Execution plan analysis
- Query performance benchmarking

Document the grain of every fact table.

Prevent double-counting when joining facts at different grains.

Use exact monetary representations such as integer minor units
or explicit decimal types. Avoid floating-point monetary calculations.

## 11. Reconciliation and business rules

Retain and extend upstream matching functionality.

Support applicable scenarios:

- Exact reference matching
- One-to-one matching
- One-to-many payment matching
- Many-to-one settlement matching
- Partial refunds
- Multiple refunds
- Amount tolerance matching
- Date-window matching
- Duplicate detection
- Missing financial records
- Ambiguous matches

Ambiguous matches must be routed for review.

Never force uncertain matches simply to improve accuracy.

Build configurable business rules containing:

- Rule ID
- Rule name
- Description
- Severity
- Threshold
- Applicable source
- Recommended action
- Active status

Example rules:

REC-001 Duplicate payment
REC-002 Refund exceeds captured payment
REC-003 Delivered order without eligible payment
REC-004 Missing invoice
REC-005 Settlement SLA breach
REC-006 Unexpected fee deduction
REC-007 Missing mandatory transaction reference
REC-008 Settlement amount mismatch
REC-009 Unmatched bank credit
REC-010 Inventory discrepancy

Document exclusions, tolerances and valid business exceptions.

## 12. Exception management

Extend the existing exception output into a persistent
exception management system.

Workflow:

Detected
→ Classified
→ Assigned
→ Investigating
→ Resolved or False Positive
→ Verified
→ Closed

Implement:

- Unique exception identifiers
- Severity classification
- Financial exposure
- Assigned department
- Responsible owner
- Creation timestamp
- SLA deadline
- Investigation status
- Root-cause classification
- Resolution notes
- Confirmed loss
- Recovery amount
- Resolution timestamp
- Audit history

Persist status transitions.

Prevent invalid transitions.

Maintain a distinction between:

- Suspected financial exposure
- Confirmed financial loss
- Recovered amount
- Unresolved discrepancy
- False positive

Never represent every unmatched transaction as revenue loss.

## 13. Business analytics

Implement meaningful analytical queries covering:

1. Transaction volume trends
2. Payment success rate
3. Reconciliation rate
4. Unmatched payment analysis
5. Settlement discrepancy analysis
6. Duplicate transaction trends
7. Refund-to-payment ratio
8. Excess refund identification
9. Settlement delay analysis
10. Exception ageing
11. Department performance
12. SLA compliance
13. Merchant-level discrepancy analysis
14. Payment channel performance
15. Monthly financial exposure
16. Recovery effectiveness
17. Root-cause distribution
18. High-value unresolved cases
19. Rolling transaction averages
20. Month-over-month changes
21. Pareto analysis of discrepancy causes
22. Data completeness
23. Source-to-target reconciliation
24. ETL performance analysis
25. Query optimization comparisons

Prioritize meaningful analyses over arbitrary query counts.

Create a KPI dictionary documenting definitions, formulas,
data sources, business interpretations and calculation limitations.

## 14. Power BI development

Power BI is a primary project deliverable.

Inspect whether Power BI Desktop supports the required local
integrations, PBIP, PBIR and TMDL workflows.

Investigate the official Microsoft Power BI Modeling MCP Server
and its compatibility with the current Codex environment.

Where supported:

- Integrate with the local semantic model.
- Create tables and relationships.
- Implement DAX measures.
- Generate Power Query transformations.
- Create calculated columns where appropriate.
- Configure report metadata.
- Develop report definitions.
- Validate DAX calculations.
- Test dataset refresh.
- Verify model relationships.

Use officially supported formats and current Microsoft documentation.

Develop the following report pages:

PAGE 1 — Executive Overview
- Total transaction value
- Reconciliation rate
- Financial exposure
- Confirmed loss
- Recovery amount
- Monthly performance trends

PAGE 2 — Transaction Reconciliation
- Matched and unmatched transactions
- Payment channel analysis
- Settlement differences
- Transaction status breakdown

PAGE 3 — Revenue Assurance
- Exposure by category
- Confirmed losses
- Refund discrepancies
- Root-cause Pareto analysis
- Recovery effectiveness

PAGE 4 — Exception Operations
- Open exceptions
- SLA breaches
- Case ageing
- Department performance
- Resolution trends

PAGE 5 — Data Quality and Pipeline Monitoring
- Data completeness
- Rejected records
- Duplicate records
- Pipeline success rate
- Execution duration

Supporting drill-through:
- Individual transaction
- Individual exception
- Merchant performance

Design requirements:

- Professional enterprise appearance
- Consistent 16:9 layout
- Accessible colors
- Clear typography
- Restrained use of KPI cards
- Meaningful visual hierarchy
- Synchronized filters
- Dynamic titles
- Drill-through interactions
- Conditional formatting
- Tooltips
- Reset filters
- Role-based access where supported

Suggested colors:

Navy: #142B49
Blue: #2563EB
Green: #15803D
Red: #DC2626
Amber: #D97706
Background: #F4F6F9

Avoid generic tutorial-style dashboards and unnecessary decoration.

If direct report creation is unavailable, create valid supported
project files wherever possible, along with DAX, Power Query,
theme files, relationship definitions and precise remaining steps.

Never generate a fake PBIX file or claim a dashboard was
successfully rendered without verification.

## 15. Excel reporting

Create a functional workbook:

Reconcile360_MIS.xlsx

Include:

- Executive Summary
- Transaction Summary
- Reconciliation Results
- Exception Register
- Refund Analysis
- Department SLA Analysis
- Data Quality
- Source-to-target reconciliation

Use meaningful applications of:

- Pivot tables, where supported
- XLOOKUP
- SUMIFS
- COUNTIFS
- IFERROR
- Conditional formatting
- Excel tables
- Data validation
- Dynamic formulas
- Charts

Automate workbook generation using appropriate Python or
available Excel automation tools.

Validate formulas and totals.

## 16. Backend API

Develop a maintainable FastAPI application.

Suggested endpoints:

GET  /health
GET  /transactions
GET  /transactions/{id}
GET  /reconciliation/summary
GET  /exceptions
GET  /exceptions/{id}
POST /exceptions/{id}/assign
POST /exceptions/{id}/resolve
GET  /analytics/exposure
GET  /analytics/sla
GET  /analytics/data-quality
GET  /pipeline/status

Implement:

- Input validation
- Pagination
- Filtering
- Appropriate HTTP response codes
- Consistent error handling
- API documentation
- Database transaction management
- Access controls for write operations
- API integration tests

Keep the API local by default.

## 17. Engineering and security standards

- Use modular architecture.
- Use type hints.
- Use meaningful naming conventions.
- Avoid unnecessary abstraction.
- Store configuration outside source code.
- Use environment variables for credentials.
- Include .env.example.
- Never commit secrets.
- Use parameterized database queries.
- Implement proper logging.
- Ensure repeatable execution.
- Prevent duplicate processing.
- Make pipeline operations idempotent.
- Implement rollback and failure recovery.
- Preserve existing user work.
- Avoid modifying unrelated databases.
- Do not access personal files.
- Do not use real banking credentials.
- Do not introduce paid services without approval.

## 18. Testing and acceptance criteria

Use Pytest and appropriate database integration testing.

Implement:

- Unit tests
- Integration tests
- Business-rule tests
- Data-quality tests
- Reconciliation tests
- API tests
- Regression tests
- Failure recovery tests
- Incremental load tests
- Performance benchmarks

Acceptance criteria:

- Zero unexplained duplicate fact records.
- Zero unresolved mandatory foreign-key violations.
- Exact monetary reconciliation at defined precision.
- Repeated ingestion does not duplicate transactions.
- Known valid refunds are accepted.
- Invalid refunds are identified.
- Ambiguous matches are routed to review.
- SQL and dashboard metrics reconcile.
- Invalid exception transitions are rejected.
- Critical automated tests pass.
- No hardcoded credentials.
- Documented recovery from a failed execution.

Measure and report:

- Precision
- Recall
- F1 score
- False-positive rate
- False-match rate
- Reconciliation coverage
- Processing throughput
- Pipeline duration
- SQL query performance
- Data validation results

Use independently verified results.

Do not fabricate performance metrics, business impact,
test results, screenshots or recovery amounts.

## 19. Repository structure

Create and maintain a professional repository similar to:

Reconcile360/
├── AGENTS.md
├── PROJECT_SPEC.md
├── ARCHITECTURE.md
├── TASKS.md
├── PROGRESS.md
├── DECISIONS.md
├── ACCEPTANCE_CRITERIA.md
├── BUSINESS_RULES.md
├── THIRD_PARTY_NOTICES.md
├── README.md
├── LICENSE
├── .env.example
├── .gitignore
├── pyproject.toml
├── docker-compose.yml
├── .github/workflows/
├── upstream/
├── config/
├── data/
├── src/
│   ├── adapters/
│   ├── etl/
│   ├── reconciliation/
│   ├── analytics/
│   ├── exceptions/
│   ├── validation/
│   └── api/
├── database/
│   ├── schemas/
│   ├── procedures/
│   ├── views/
│   ├── analysis/
│   └── tests/
├── powerbi/
├── excel/
├── notebooks/
├── tests/
├── scripts/
├── docs/
└── reports/

Adapt the structure based on the actual upstream repository.

## 20. Documentation and portfolio readiness

Produce:

- Professional README
- Architecture diagram
- Entity relationship diagram
- Business requirements
- Data dictionary
- KPI dictionary
- Data lineage
- Source-to-target mappings
- Installation instructions
- Configuration guide
- API documentation
- Test results
- Performance benchmarks
- Troubleshooting guide
- Dashboard screenshots where verified
- Executive business summary
- Business recommendations
- Known limitations
- Upstream attribution
- Original contribution summary

Additionally create:

docs/INTERVIEW_GUIDE.md

Explain:

- Why this project was developed
- Architecture choices
- How reconciliation works
- Database design decisions
- SQL and DAX calculations
- Error handling
- Technical challenges
- Improvements made over the upstream repository
- Limitations
- Potential interview questions and answers

I must be able to thoroughly understand and defend the project
during a technical interview.

## 21. Implementation priorities

My time is limited.

Reuse verified upstream functionality and avoid unnecessary
redevelopment.

Priority 1:
- Environment audit
- Baseline verification
- Dataset integration
- SQL database
- ETL
- Reconciliation
- Business analytics

Priority 2:
- Power BI
- Data quality
- Excel reporting
- Exception management

Priority 3:
- REST API
- Docker
- CI/CD
- Performance optimization
- Documentation

Complete all feasible priorities.

Do not allow optional features to prevent delivery of a
functioning core project.

## 22. Autonomous execution protocol

Maintain the following files throughout development:

AGENTS.md
Permanent implementation and operating instructions.

PROJECT_SPEC.md
Complete project requirements from this prompt.

TASKS.md
Detailed implementation checklist with completion status.

PROGRESS.md
Current stage, completed work, outstanding work and blockers.

DECISIONS.md
Important architectural decisions and their reasoning.

ACCEPTANCE_CRITERIA.md
Verification requirements and actual results.

At the beginning of every subsequent session, read these files
before modifying the codebase.

After each meaningful implementation stage:

1. Run relevant tests.
2. Inspect failures.
3. Correct issues.
4. Repeat tests.
5. Update project tracking files.
6. Create a meaningful local Git commit when appropriate.
7. Continue to the next stage.

Never fabricate Git history or backdate commits.

If a tool is unavailable, investigate alternative supported methods.

If a step requires user intervention, consolidate related requests
into a single concise message whenever possible.

Continue independent work while waiting for decisions.

## 23. Permissions and decision-making

You may independently perform routine project-local operations
within the permissions provided by the environment.

This includes:

- Creating and editing project files
- Cloning the authorized baseline repository
- Creating virtual environments
- Installing project-local dependencies
- Running tests
- Debugging
- Refactoring
- Generating sample datasets
- Creating the dedicated project database when authorized
- Executing SQL against that dedicated database
- Generating reports
- Creating local Git commits

Ask before:

- Deleting unrelated or existing user data
- Modifying unrelated databases
- Making system-wide configuration changes
- Installing software requiring elevated privileges
- Using paid services
- Publishing or pushing to external repositories
- Sharing source code or data externally
- Accessing sensitive credentials
- Making irreversible changes

Respect all actual environment permissions and approval controls.

## 24. Definition of completion

The project is complete when:

- The verified baseline engine is integrated.
- Custom analytical components are functional.
- Data ingestion is reproducible.
- The SQL warehouse is operational.
- Reconciliation results are persisted.
- Data quality checks are automated.
- Analytics queries produce verified results.
- Dashboard deliverables are implemented and validated to
  the extent supported by local integrations.
- Excel reporting is functional.
- Exception workflows are operational.
- Automated tests pass.
- Technical documentation is complete.
- Original contributions are clearly distinguished.
- Remaining manual steps and limitations are explicitly recorded.

Never claim completion solely because files were generated.

## 25. Begin execution now

Start with the following:

1. Inspect the current working directory.
2. Inspect my local development environment.
3. Create the permanent project instruction and tracking files.
4. Clone and inspect the authorized baseline repository.
5. Verify its licensing, source structure and dependencies.
6. Establish a clean isolated development environment.
7. Execute and evaluate its original tests.
8. Produce a baseline-versus-target gap analysis.
9. Finalize a practical implementation architecture.
10. Begin implementing the highest-priority components.

Do not ask me to manually perform routine work that you can
complete through available tools.

Do not stop after the environment audit or planning phase.

Provide concise milestone updates and continue implementation
until completion or a genuine blocker is encountered.

The primary objective is to produce a distinctive, technically
credible, thoroughly tested and interview-ready portfolio project.
# 26. MANDATORY BASELINE-FIRST DEVELOPMENT PROTOCOL

This section takes precedence over any conflicting implementation
or execution instructions above.

The original open-source project must be properly established,
executed, tested, debugged and verified in my local environment
before developing any Reconcile360-specific functionality.

Do not immediately start modifying the original codebase.

The development process must follow these sequential stages.

## STAGE 0 — Local Environment Readiness

Before executing the baseline project:

1. Inspect the operating system and development environment.
2. Identify compatible Python versions.
3. Verify Git, terminal and package manager availability.
4. Inspect available disk space and relevant system resources.
5. Identify required dependencies and compatibility issues.
6. Detect missing software and configuration requirements.
7. Create an isolated virtual environment.
8. Avoid conflicts with existing Python installations.
9. Document all environment configurations.
10. Resolve environment-level blockers wherever permitted.

Create:
docs/baseline/ENVIRONMENT_AUDIT.md

## STAGE 1 — Establish the Original Baseline Repository

Official source:
https://github.com/RUSHAB3979/recon-agent

Requirements:

- Clone the original repository locally.
- Preserve its original source code and directory structure.
- Preserve its license and copyright notices.
- Record the upstream repository URL.
- Record the original commit SHA.
- Record the original branch and dependency versions.
- Maintain a pristine, unmodified baseline reference.
- Create a separate working copy or Git branch for compatibility fixes.
- Verify that all required repository files are present.
- Inspect installation scripts before executing them.
- Inspect the README, Makefile, source code, tests and documentation.

Establish the original execution environment according to the
repository's verified requirements.

Do not introduce custom business rules, database components,
dashboards or Reconcile360 features during this stage.

Create:
docs/baseline/BASELINE_SETUP.md
docs/baseline/UPSTREAM_REFERENCE.md
docs/baseline/DEPENDENCY_REPORT.md

## STAGE 2 — Complete Baseline Codebase Analysis

Perform a thorough technical analysis of the original project.

Understand and document:

- Overall architecture
- Entry points
- Execution sequence
- Module responsibilities
- Internal dependencies
- Data generation mechanism
- Input schemas
- Output schemas
- Matching algorithms
- Reconciliation logic
- Business rules
- Financial calculations
- Exception detection
- Error handling
- Logging
- Audit mechanisms
- Test coverage
- Optional external integrations
- Configuration requirements
- Known implementation limitations

Trace the complete data flow from source ingestion to final output.

Identify reusable components, tightly coupled modules,
redundant logic, incomplete features and potential integration issues.

Create:
docs/baseline/CODEBASE_ANALYSIS.md
docs/baseline/BASELINE_ARCHITECTURE.md
docs/baseline/DATA_FLOW.md

## STAGE 3 — Execute the Original Project End-to-End

Execute every documented and applicable baseline workflow.

This includes, where supported:

- Original sample dataset loading
- Synthetic dataset generation
- Development dataset execution
- Primary dataset execution
- Stress dataset execution
- Transaction normalization
- Reconciliation processing
- Matching algorithms
- Refund allocation
- Exception detection
- Financial exposure calculation
- Metrics generation
- CSV export
- HTML dashboard generation
- Decision journal generation
- Audit verification
- Automated test suite
- Benchmark execution

Inspect the actual repository commands before execution.

Use platform-compatible equivalents on Windows when necessary.

Execute all locally available functionality without requiring
paid API services.

Optional external integrations that require credentials must be
identified separately and must not be reported as verified.

Capture:

- Commands executed
- Execution timestamps
- Exit codes
- Standard output
- Error output
- Execution duration
- Generated files
- Generated metrics
- Warnings
- Failed operations

Save reproducible execution evidence under:

artifacts/baseline/logs/
artifacts/baseline/outputs/
artifacts/baseline/metrics/
artifacts/baseline/test_results/

Exclude unnecessary generated files, credentials and large
artifacts from Git tracking.

## STAGE 4 — Baseline Testing and Consistency Verification

Do not assume successful execution means correct execution.

Perform the following verification categories.

### 4.1 Functional testing

Verify that every documented core feature produces its
expected output.

### 4.2 Unit testing

Execute the complete original unit test suite.

Investigate failures, skipped tests and warnings.

### 4.3 Integration testing

Verify that individual modules communicate correctly and
that the complete processing pipeline works end-to-end.

### 4.4 Data integrity testing

Check:

- Missing records
- Unexpected duplicates
- Invalid data types
- Incorrect transaction references
- Broken relationships
- Invalid monetary calculations
- Incorrect record counts
- Unexpected negative amounts
- Inconsistent currencies
- Invalid timestamps

Distinguish intentionally injected anomalies from actual
implementation failures.

### 4.5 Financial reconciliation testing

Verify:

- Payment totals
- Refund totals
- Settlement totals
- Bank credit totals
- Fee calculations
- Tax calculations
- Expected discrepancies
- Unmatched transactions
- Financial exposure calculations

Independently recompute representative expected results.

Avoid using the same implementation logic as both the
calculation and its verification mechanism.

### 4.6 Reproducibility testing

Execute the deterministic baseline pipeline at least three
times using identical input data, configuration and seeds.

Compare:

- Record counts
- Matching results
- Exception classifications
- Financial totals
- Benchmark scores
- Generated reports

Identical deterministic inputs must produce consistent
business results.

Exclude expected variable metadata such as execution timestamps
and run identifiers from equality comparisons.

Investigate unexplained differences.

### 4.7 Failure handling and edge-case testing

Using isolated test fixtures, evaluate:

- Empty input files
- Missing input files
- Malformed CSV records
- Duplicate transaction identifiers
- Missing mandatory columns
- Invalid dates
- Invalid amount formats
- Unsupported transaction types
- Partial refunds
- Multiple refunds
- Ambiguous matching
- Missing settlement references
- Interrupted execution
- Repeated execution

Verify that failures are handled predictably without silently
corrupting business results.

### 4.8 Performance testing

Measure:

- Total execution time
- Dataset processing throughput
- Memory consumption where practical
- Performance across available dataset sizes
- Stress dataset behaviour
- Potential performance bottlenecks

Record measurements against the actual local hardware.

Create:
docs/baseline/BASELINE_TEST_REPORT.md
docs/baseline/CONSISTENCY_REPORT.md
docs/baseline/PERFORMANCE_BENCHMARK.md

## STAGE 5 — Error Identification and Resolution

Identify every relevant problem encountered during setup,
execution and verification.

Classify issues into:

- Environment incompatibility
- Dependency conflict
- Missing configuration
- Installation failure
- Runtime error
- Logical defect
- Incorrect business calculation
- Data integrity violation
- Test failure
- Output inconsistency
- Performance bottleneck
- Documentation inconsistency
- Unsupported external integration

Maintain an issue register containing:

- Issue ID
- Description
- Severity
- Affected module
- Reproduction steps
- Expected result
- Actual result
- Root cause
- Proposed fix
- Implemented fix
- Retest result
- Current status

Severity classifications:

P0 — Critical
Project cannot execute, data corruption or fundamentally
incorrect financial results.

P1 — High
Core functionality produces incorrect results or fails.

P2 — Medium
Non-critical functionality is incomplete or unreliable.

P3 — Low
Minor usability, documentation or maintainability issue.

Resolution requirements:

1. Diagnose the root cause.
2. Implement the smallest appropriate correction in the
   separate baseline-fixes branch or working copy.
3. Preserve the original upstream reference.
4. Add regression tests for confirmed defects.
5. Rerun affected tests.
6. Rerun the complete baseline test suite.
7. Verify that the fix introduces no regressions.
8. Document the correction and its effect.

Never hide failures by deleting tests, weakening assertions,
hardcoding expected outputs or suppressing meaningful errors.

Create:
docs/baseline/ISSUE_REGISTER.md
docs/baseline/ROOT_CAUSE_ANALYSIS.md
docs/baseline/BASELINE_FIXES.md

## STAGE 6 — Output and Result Verification

Compare actual locally generated results against:

- Original repository documentation
- Published benchmark results
- Original test expectations
- Available ground-truth labels
- Independently calculated reference values
- Expected business behaviour

Inspect generated CSV files, reports, metrics and dashboards.

Verify that:

- Output files exist and are readable.
- Output schemas are correct.
- Required fields are populated.
- Monetary totals are internally consistent.
- Exception classifications are traceable.
- Matched records contain valid references.
- Reports agree with underlying data.
- HTML dashboards render correctly where browser verification
  is available.
- Audit verification succeeds.
- Benchmark differences are investigated and explained.

Do not manipulate results to reproduce published metrics.

A legitimate algorithmic limitation must be documented
separately from a software defect.

Do not demand perfect matching accuracy when the original
system intentionally abstains from uncertain matches.

Create:
docs/baseline/OUTPUT_VERIFICATION.md
docs/baseline/BENCHMARK_COMPARISON.md

## STAGE 7 — MANDATORY BASELINE ACCEPTANCE GATE

Before starting Reconcile360 development, verify the following:

[ ] Original repository successfully cloned.
[ ] Original source reference preserved.
[ ] License and attribution verified.
[ ] Local environment properly configured.
[ ] Required dependencies installed.
[ ] Original architecture understood.
[ ] Core workflows executed successfully.
[ ] Original automated tests executed.
[ ] Critical test failures resolved.
[ ] Development dataset processed.
[ ] Primary dataset processed.
[ ] Stress dataset processed.
[ ] Input and output schemas verified.
[ ] Financial calculations independently checked.
[ ] Exception results verified.
[ ] Repeated execution consistency established.
[ ] Reports and exports verified.
[ ] Audit functionality verified.
[ ] Performance benchmark recorded.
[ ] All P0 and P1 issues resolved.
[ ] Remaining limitations documented.
[ ] Reproduction instructions verified.

For every checklist item, provide actual verification evidence.

Use only these statuses:

- PASS
- FAIL
- BLOCKED
- NOT APPLICABLE

NOT APPLICABLE requires a documented technical justification.
It must never be used to bypass an uncompleted core requirement.

Create the final report:

docs/baseline/BASELINE_ACCEPTANCE_REPORT.md

Include:

1. Original repository information
2. Environment audit summary
3. Installation status
4. Dependency status
5. Execution results
6. Test results
7. Reproducibility results
8. Financial verification results
9. Benchmark comparisons
10. Identified defects
11. Implemented fixes
12. Remaining limitations
13. Reusable components
14. Integration risks
15. Final readiness decision

The final readiness decision must be one of:

READY FOR DEVELOPMENT
BLOCKED — BASELINE FIXES REQUIRED

Do not begin custom feature development while critical
baseline requirements remain failed or blocked.

Non-critical optional integrations may remain unavailable
if clearly documented and independent of the required workflows.

If a genuine blocker requires my intervention, provide the
specific issue and the minimum action required from me.

## STAGE 8 — Establish a Verified Development Reference

Once baseline acceptance is achieved:

- Preserve the verified working configuration.
- Record the validated dependency versions.
- Record the successful execution commands.
- Preserve the baseline test results.
- Store the benchmark metrics in a machine-readable format.
- Record the upstream and corrected baseline commit SHAs.
- Create a local Git tag for the verified working baseline
  where appropriate.
- Establish a separate Reconcile360 development branch.

Suggested Git references:

upstream-original
baseline-fixes
baseline-verified-v1
feature/reconcile360

Ensure custom development can always be compared against
the original verified implementation.

## STAGE 9 — Begin Reconcile360 Development

Only after the baseline has passed the acceptance gate:

1. Perform the baseline-versus-target gap analysis.
2. Finalize integration architecture.
3. Identify components to reuse.
4. Identify components requiring modification.
5. Identify new components to develop.
6. Update PROJECT_SPEC.md and TASKS.md.
7. Begin implementation of Reconcile360.
8. Continue autonomously through the remaining project stages.

Maintain baseline regression tests throughout development.

After every major custom modification:

- Test the newly implemented functionality.
- Rerun relevant baseline tests.
- Compare the results against the verified reference.
- Investigate unexpected behavioural changes.
- Document intended differences.
- Prevent regressions.

Preserve existing correct financial and reconciliation logic
unless an explicitly justified design change requires modification.

## STAGE 10 — Execution Discipline

The mandatory development order is:

ENVIRONMENT INSPECTION
        ↓
ORIGINAL BASELINE SETUP
        ↓
CODEBASE UNDERSTANDING
        ↓
END-TO-END EXECUTION
        ↓
TESTING AND CONSISTENCY CHECKS
        ↓
ERROR IDENTIFICATION
        ↓
ROOT-CAUSE ANALYSIS
        ↓
FIXES AND REGRESSION TESTING
        ↓
OUTPUT AND RESULT VERIFICATION
        ↓
BASELINE ACCEPTANCE
        ↓
VERIFIED BASELINE SNAPSHOT
        ↓
CUSTOM PROJECT DEVELOPMENT
        ↓
INTEGRATION AND VALIDATION
        ↓
FINAL PROJECT DELIVERY

Do not skip stages merely to accelerate development.

Do not perform unnecessary refactoring during baseline setup.

Do not repeatedly request my confirmation for routine technical
operations that are already authorized.

Proceed autonomously from one successful stage to the next.

I should primarily be involved in significant decisions,
genuine blockers and final deliverable review.

Begin with Stage 0 immediately.
Stage 9 integration design in ARCHITECTURE.md. Keep accepted engine behind a membership-only adapter and preserve all upstream outcomes.
