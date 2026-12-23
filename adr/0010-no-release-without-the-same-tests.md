# ADR-10: No agent version goes live without passing the same tests
**Status:** Accepted, 23 December 2026

**Context:** Changing one sentence in a prompt can improve one answer and break ten others. Our stand-in models passed every test, while the first run with a real Qwen 4B model passed only 60% of the safety cases and 31% of the answers.

**Decision:** Models, prompts, tools, minimum scores and policies together make one version. Every version runs the same cases. It is released only if each stage reaches its minimum and none got worse. MLflow keeps every version, released or blocked.

| Rejected | Why |
|---|---|
| Test only what changed | The parts depend on each other |
| One total score | A good average can hide a safety failure |
| Trust the stand-ins | They hid real problems |

**Consequences:** A release with real models takes longer. The report names what changed, so a failure is quick to trace. After the fixes the same model passed 100% of safety, 92 to 100% of answers and 97% of routing.

**Revisit when:** the cases no longer catch what customers report.
