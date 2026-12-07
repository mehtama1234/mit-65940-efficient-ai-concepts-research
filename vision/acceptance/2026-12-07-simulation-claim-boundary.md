# Simulation claim boundary for planning and precision recipes

Date: 2026-12-07

RooflineOS no longer returns `READY_TO_DEPLOY` for the deterministic mission planner. A candidate that satisfies the solver's modeled constraints is labeled `SIMULATED_FEASIBLE`; it carries no execution or deployment authority. The Mission Control comparison calls its selected entry the lowest-cost simulated-feasible candidate.

BitSmith recipe ranking now selects the lowest deterministic synthetic tensor MSE only. Its API identifies the evidence as simulated, says task quality was not evaluated, and omits the previous MSE-derived task-accuracy-drop percentage and PASS/WARN/BLOCK quality gate. The UI labels memory and decode values as estimates and states that no model was quantized or compiled and no task or target evaluation occurred. The mission summary also labels its precision metric as a synthetic MSE ratio and marks task quality unknown.

This closes misleading simulated readiness and task-quality labels in these RooflineOS paths. It does not establish compiler support or precision-family acceptance. A real gate still needs a pinned source checkpoint, calibration data, compiler and target runtime, matched original/default/selected artifacts, task-quality suite, and measured target resource results. Historical append-only records remain unchanged; their original evidence and wording are preserved as historical records.

## Verification

- `python -m pytest -q platform/backend/tests platform/router/tests`: 99 passed.
- `npm run typecheck && npm run build`: passed.
- `python platform/e2e/verify_app.py`: desktop and mobile passed across all seven workspaces, light and dark themes, with no console errors, failed API calls, or overflow.
