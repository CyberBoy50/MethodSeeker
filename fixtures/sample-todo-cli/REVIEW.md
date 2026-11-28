# Review: Habit CLI

**Verdict: FAIL** — 2/12 checks passed, 0 failed, 0 skipped, 10 unmarked.

| ID | Category | Check | Result | Note |
|---|---|---|---|---|
| SEC-01 | Security | No secrets, tokens or passwords in code, docs or state files | pass | grep found no secrets |
| SEC-02 | Security | All user input is validated; errors are clear and never leak internals | unmarked |  |
| SEC-03 | Security | Dependencies are known and pinned; no untrusted code is executed | unmarked |  |
| SEC-04 | Security | File and network access is limited to what the feature needs | unmarked |  |
| TEST-01 | Tests | Full test suite passes | pass | suite green on sample run |
| TEST-02 | Tests | Happy path and edge cases are covered | unmarked |  |
| TEST-03 | Tests | No test is skipped, xfail-ed or commented out without a recorded reason | unmarked |  |
| DOC-01 | Docs | README covers install, usage and at least one worked example | unmarked |  |
| DOC-02 | Docs | Brief, design and plan docs exist and match what was built | unmarked |  |
| QUAL-01 | Quality | No leftover TODO/FIXME, debug prints or dead code | unmarked |  |
| QUAL-02 | Quality | Code follows the design decisions (architecture, file layout, naming) | unmarked |  |
| QUAL-03 | Quality | Sample project / fixture runs end to end | unmarked |  |

## Blockers

- SEC-02 (Security): All user input is validated; errors are clear and never leak internals — unmarked
- SEC-03 (Security): Dependencies are known and pinned; no untrusted code is executed — unmarked
- SEC-04 (Security): File and network access is limited to what the feature needs — unmarked
- TEST-02 (Tests): Happy path and edge cases are covered — unmarked
- TEST-03 (Tests): No test is skipped, xfail-ed or commented out without a recorded reason — unmarked
- DOC-01 (Docs): README covers install, usage and at least one worked example — unmarked
- DOC-02 (Docs): Brief, design and plan docs exist and match what was built — unmarked
- QUAL-01 (Quality): No leftover TODO/FIXME, debug prints or dead code — unmarked
- QUAL-02 (Quality): Code follows the design decisions (architecture, file layout, naming) — unmarked
- QUAL-03 (Quality): Sample project / fixture runs end to end — unmarked
