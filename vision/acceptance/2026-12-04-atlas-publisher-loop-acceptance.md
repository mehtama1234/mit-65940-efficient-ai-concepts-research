# Closed-Loop Platform Acceptance Update — Atlas Publisher Loop

This snapshot records a revision-scoped integration check for the Atlas review-ledger publisher. It demonstrates safe local PR mechanics and preserves the review gate; it does not claim that a public Atlas claim was published or that the end-to-end platform is complete.

## Exact source revisions

| Repository | Revision | Ref at verification |
|---|---|---|
| RooflineOS / MIT 6.5940 | `419965c582d59ea6a925f62ee0c5daf4eb720c3d` | `main` |
| Frontier Signal Atlas / AgentOS | `4f2c3eb5effae90a2c969426d003de2fe7170a39` | `codex/agentos-fail-fast-plan-verifiers`, open draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |

Both revisions were checked out under `/tmp/atlas-publish-acceptance` as independent repositories.

## Verification completed

- Atlas backend suite: **76 passed** in the working checkout and from the exact fresh clone.
- The Atlas Studio CI test command, `python -m pytest -q platform/backend/tests platform/experiments/extraction-factorial-v3`, passed from the exact fresh clone: **82 passed**.
- Atlas `scripts/validate_all.py`: **passed** from the exact fresh clone; 90/90 trends, 111 signals, 23/23 bet memos, and 103 generated HTML pages validated.
- Atlas publisher integration test: **passed** against a disposable bare Git remote and a local `gh` shim. It validated the frozen proposal, pushed only the deterministic proposal branch, created one PR URL, reused the same remote commit and PR URL on retry, and left the source branch unchanged.
- RooflineOS cross-repository plan-review E2E from the same fresh pair: **passed**. It read the Atlas evidence packet at SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, compiled five plan candidates, and passed five AgentOS verifiers. The final `DecisionReceipt=hold`; `claims_allowed=false` and `execution_authorized=false`.
- Atlas PR Studio run [47243109429](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47243109429) on exact revision `4f2c3eb`: `studio` **passed** in 1m02 and `e2e-playwright` **passed** in 2m37.
- Atlas validation run [47243109438](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47243109438): **success** on exact revision `4f2c3eb`.
- Atlas CI and GitHub Pages run [47243109537](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47243109537): `validate-and-deploy` **passed**; the `deploy` job was **skipped** for this pull request. The required Atlas PR checks are green on exact revision `4f2c3eb`.
- Manual Studio run [47242427695](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47242427695) duplicated the PR E2E run and its Playwright job was cancelled after the PR-triggered run started. The PR-triggered run above is the authoritative check.
- The prior Studio run [47241163498](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47241163498) failed at revision `bbc41ae` because its publisher-test fixture tried to clone a shallow Git checkout into a bare remote; Git rejected updating a shallow root. Revision `4f2c3eb` changes the fixture to create a synthetic full root commit over the same checked-out tree. The fixture now passes both from a shallow clone and the exact fresh checkout; CI must complete before the remote gate is considered green.

## What changed

The local publisher integration test exposed that a retry could reuse an existing proposal branch and PR but return a newly generated, unpushed local commit in its result. The publisher now reports the actual remote commit when it reuses a branch. The test also exercises deterministic branch content and verifies that rerunning publication reuses one PR URL without changing the source branch.

The test uses a disposable local Git remote and a fake `gh` executable. It proves the publisher's repository and idempotency behavior, not authentication or live GitHub write behavior. No claim data was published and no PR was merged. Draft PR #6 remains subject to human review.

## Remaining gaps

The publication result and CI status are still not appended to the database outbox. A real authenticated GitHub publication has not been exercised for a Meaning Review proposal. Workload-matched task-quality evaluation, target-backed serving measurements, shared enforceable budgets, and authenticated approval identity remain open end-to-end requirements.
