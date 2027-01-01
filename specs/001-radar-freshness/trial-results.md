# Spec Kit trial status

Base: design staging commit 76cb5a0b70825a98f222490182aa3a4401ee2824. Tool: official github/spec-kit v1.5.1, commit 76b80b5f439b7413978c2b28c752a09f92918b3e. Installed in isolated temp environment and initialized with native Codex integration (events disabled). Nine generated Codex skills, official templates and scripts; no other extension or runtime login. Spec, plan and tasks used in this same agent session; did not run nested Codex or a live independent 13-agent run.

## Evidence
- New Node contract test failed on baseline (missing new shared function); all 9 new assertions pass after implementation, plus existing Node suites.
- 19 existing coordinator tests pass; 10/10 evaluation fixtures, experiment zero regressions. The 31 Python tests have the same three parser fixture errors before and after the patch on this restricted computer; no isolation changes. Existing branch CI passed these tests on a real runner before the trial.
- Browser acceptance covers 390/1440, RU/EN, excessive future timestamp, stale flag, timer expiry, malformed payload, failed refresh, cache and recovery. Local Chromium sandbox preflight failed. Candidate CI must confirm this test and the unchanged full suite; no claim of pass before then.
- Traceability: FR-001/002 → T002/T003/T006; FR-003/005 → T004/T006; FR-004 → T005/T006; SC-001–003 → T007/T008. No outstanding feature behavior in design; execution acceptance remains pending.

## Comparison
Previous 13-role flow is strong at independent visual, privacy, testing and judgment checks on a candidate; it is not replaced. Spec Kit adds reviewed requirements before any edits, a plan and explicit requirement-to-task links, which surfaced clock skew and stale-count edge cases. Nine generated skills and seven feature documents create additional context/maintenance; reserve full SDD for medium/large changes, use normal fixes for small repairs. One trial cannot establish improved speed, token savings or defect rate against an independent control. Recommend feeding the approved spec and acceptance criteria into existing role packets instead of adding extra reviewer roles. Do not mark the product ready for release on an agent verdict alone.

## Reproduce
Install pinned version from official v1.5.1 source to a reviewable environment; the branch contains the resulting skills and templates. Use only repository-specific skills, set `SPECIFY_FEATURE_DIRECTORY=specs/001-radar-freshness` before subsequent plan/tasks commands; actual build still uses ordinary tests. No scheduled runner, deployment, main update or merge was requested.

## CI follow-up (2027-01-01)
Run 53191269467 passed the full initial build and verification suite, the new real browser acceptance, the actual Python server browser checks and sandboxed Chromium startup. Both jobs failed at the existing logic-only scenario fixture: its filter mock lacked querySelector for the new-today option. Reproduced the exact TypeError locally; added the modeled option and an assertion for the initial zero count. The scenario and Node regression suites now pass locally. Rerun both jobs on the corrected commit; no security policy or product behavior was weakened.

Run 53192484848 passed offline_agent_qa (including sandbox startup), the new browser test, initial build, fixture-role canary and real Python server browser checks. Hosted radar failed because Python-generated snapshot timestamps contain six fractional digits; the new shared parser had inadvertently restricted them to three. Reproduced the exact format rejection in Node, introduced a snapshot-only normalization (tender cutoff validation unchanged) and added five regression assertions plus a microsecond browser response. Full CI must be rerun.

Final run [53196103538](https://github.com/vsenek/tenderpilot/actions/runs/53196103538) on commit 58e47a7 completed successfully in both jobs. 14 freshness assertions, 31 Python tests, 19 coordinator tests, real RU/EN browser acceptance, hosted and two-account browser scenarios, sandbox probe and no-network isolated parser all passed. Role canary was fixture-backed; no live Spec Kit orchestration or deployment is claimed.
