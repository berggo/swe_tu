# Test report

Release run at 2026-11-29T15:19:10+00:00. All 30 registered cases passed: 4 unit, 20 integration and 6 system cases. The baseline run passed 28 cases. CR-01 revised T12 and added T24 and T30.

## Case-by-case evidence

[test-results.csv](test-results.csv) contains one row for every case with its ID, requirements, design technique, inputs, expected result, actual observations, status and executable test method. [release.json](evidence/release.json) records the observations directly from assertions and includes all 30 latency samples. [baseline.json](evidence/baseline.json) records the earlier behavior.

## Execution environment and method

CPython 3.12.14, SQLite 3.53.1, Linux 6.18.57 on x86_64. The host reports an AMD EPYC 9V74 processor. Test databases used the local filesystem. The run used standard-library unittest, trace and a separate uninstrumented pass for all observations. The suite can be repeated from the repository root with python verify.py --output build/verification.json.

| Release gate | Observed | Decision |
| --- | --- | --- |
| Automated cases and registration | 30 passed, 0 failed, 0 skipped. Discovered IDs match the full case register. | Pass |
| Single remaining seat, T17 | 10 successful issues, 10 SOLD_OUT responses, one active row in every paired trial. | Pass |
| Roster latency, T21 | 1,000 rows per call. Min 0.958 ms, p95 1.316 ms, max 1.364 ms over 30 warm reads. Limit 250 ms. | Pass |
| Repeat and compatibility, T12/T24/T30 | A repeat has false permission, the two racing requests give one ADMIT, and a pre-change record retains its first timestamp. | Pass |
| Coverage | 159 of 168 measured executable lines, 94.64% against the 85% gate. | Pass |
| Defects and traceability | All logged defects closed. All 12 Must requirements have passing tests. | Pass |

## Line coverage

| Production module | Hit | Executable | Line coverage | Unobserved lines |
| --- | ---: | ---: | ---: | --- |
| src/__init__.py | 0 | 0 | empty module | — |
| src/__main__.py | 0 | 2 | 0.0% | 1, 3 |
| src/cli.py | 47 | 50 | 94.0% | 15, 16, 18 |
| src/rules.py | 17 | 17 | 100.0% | — |
| src/service.py | 73 | 74 | 98.6% | 10 |
| src/store.py | 22 | 25 | 88.0% | 14, 15, 16 |

The denominator is executable Python lines reported by CPython trace for every file in src. SQL, tests and the runner are excluded. Subprocesses and worker threads execute in the functional suite but do not contribute line counts to the main-thread trace. This accounts for the unobserved launcher, some argument-error paths and the real clock line. The Store initialization cleanup path was not exercised in-process.

Line coverage establishes which statements the instrumented run reached. A reached condition can still have an untested outcome. The allocation decision table, adverse inputs, database rollback, repeated-entry clocks and two-connection trials supply independent oracles. The latency result is local to this fixture and host.

## Defects and change verification

The [defect log](process/defects.md) records the storage constraint correction, the duplicate-holder coverage gap and the missing connection lifecycle in the architecture diagram. The three CR-01 regression cases initially observed the baseline behavior. The test-first commit records that intermediate state. After the service change, all three cases pass with the original attendance counts.
