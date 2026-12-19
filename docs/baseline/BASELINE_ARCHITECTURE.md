# Runtime architecture
datagen CLI → GenConfig + generator → entities and io → synthetic CSVs. config sets family mixtures, generator plans cases, creates unique IDs, catalogue supplies non-overlapping vocabulary, narration produces bank text. Labels and allocation truth are separate files.

controller.reconcile → normalize.load_batch + caseload.load_caseload → run_ladder → LadderIndex → _verdict → RunResult. ExactJoinPass precedes RefundCorroborationPass. Both use the shared claim and abstention contracts. The late import in passes avoids a cycle with recovery. Controller rejects repeat consumption. Optional adjudicator uses declining, scripted or live readers with confidence and budget gates. Never use live readers in offline runs.

RunResult feeds exceptions and journal. audit verifies linked JSON records and handles separate overrides. metrics.report and dashboard depend on score and reference baselines, so they require labeled datasets. Tools measure ambiguity, regenerate README tables, and run fixed holdouts. No persistent database or server.
