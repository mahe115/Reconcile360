# Local API and case workflow

Start the API as shown in README. Interactive OpenAPI is at /docs and machine-readable definitions at /openapi.json. Reads are anonymous on loopback. Access is for a trusted single-user environment. No production authentication, tenant isolation or identity proof. Never expose this demo publicly.

|GET path|Contents|
|---|---|
|/health|Database round trip|
|/transactions and /transactions/{id}|All events, optional batch and kind, or one event|
|/exceptions and /exceptions/{id}|Current cases, optional batch, state and department, or one case|
|/exceptions/{id}/history|Transition actor, timestamp and changes|
|/analytics/exposure and /analytics/sla|State balances and department breaches|
|/analytics/data-quality and /pipeline/status|Row controls and successful or failed loads|
|/reconciliation/summary|Outcomes and paise by batch|

List endpoints accept limit 1–500 (default 50) and offset ≥0. Use the full batch-prefixed ID from the response. Amounts, loss and recovered are integer paise. For a private local write session set R360_WRITE_KEY from a secure environment before launching. No key disables mutations. Supply an Authorization header containing Bearer followed by that key. Actor names are supplied by the caller.

|POST suffix after /exceptions/{id}|JSON fields in addition to actor|Allowed result|
|---|---|---|
|/transition|target|Detected → Classified, Assigned → Investigating, Resolved or False Positive → Verified, Verified → Closed|
|/assign|owner|Classified → Assigned|
|/resolve|cause, notes, integer loss and recovered, optional false_positive|Investigating → Resolved or False Positive|

The API validates nonnegative values, rejects recovery above loss and refuses a loss on false positives. State updates check the previous value in SQL and append an audit record in the same transaction. HTTP 403 indicates a missing or incorrect key, 404 an unknown ID, 409 a stale or invalid transition and 422 invalid parameters. See tests/test_platform.py for the end-to-end example on isolated fixtures.
