# Verification plan

## Strategy and release gates

Pure rule tests isolate validation without a database. Integration tests exercise the service against SQLite with a controlled clock and use independent file connections where isolation matters. System tests run the documented CLI with a fresh process for each command, so they also exercise argument parsing, file selection, JSON responses and persistence.

**Tools and fixtures.** Python unittest, sqlite3, subprocess, concurrent.futures, tempfile and a monotonic performance timer are sufficient. Fixtures use synthetic holder codes. The machine-readable case register is [test-cases.csv](test-cases.csv). Each row declares its requirement, inputs, oracle, technique and test level before execution.

**Entry criteria.** Baseline acceptance examples and a state model are available. The scope of each use case, three status values and error precedence are agreed in the specification. Each test gets an isolated database or temporary directory.

**Exit criteria.** Every Must requirement has at least one passing linked case. All automated cases pass. The race and latency thresholds are met. Every production Python module is included in the line-coverage report, with at least 85% line coverage overall. No open high-severity defect remains. A failed gate blocks the release tag until investigated.

### Equivalence partitioning and boundaries

| Property | Valid partitions / examples | Invalid boundaries / examples | Cases |
| --- | --- | --- | --- |
| Event capacity | 1, 1,000 | 0, 1,001, non-integer | T01, T02 |
| Trimmed title length | 1, 80 | blank, 81, internal newline | T01, T02 |
| Holder code | H-0000 to H-9999 | 3 or 5 digits, wrong prefix, non-ASCII digits | T03, T04, T20 |
| Seats remaining | 1 permits one issue | 0 refuses a new holder | T05, T17 |
| Event-scoped ticket | Existing ticket in selected event | Missing, wrong event, out-of-range argument | T13, T27 |

<!-- page -->

## Decision and state oracles

Read the rows from top to bottom. A dash indicates that the condition does not affect that decision.

| Valid holder | Event exists | Active holder | Free seat | Issue result | Test |
| --- | --- | --- | --- | --- | --- |
| No | — | — | — | INVALID_HOLDER | T04, T20 |
| Yes | No | — | — | EVENT_NOT_FOUND | T16 |
| Yes | Yes | Yes | Either | DUPLICATE_HOLDER | T06 |
| Yes | Yes | No | No | SOLD_OUT | T05, T17 |
| Yes | Yes | No | Yes | Create ISSUED | T05, T07, T08 |

| Before | Action | Expected observation | Case |
| --- | --- | --- | --- |
| ISSUED | Cancel | CANCELLED, available increases by 1 | T08 |
| ISSUED | Admit | ADMITTED, one timestamp | T11 |
| ADMITTED | Cancel | ALREADY_ADMITTED, state preserved | T09 |
| ADMITTED | Admit | REPEAT, allow_entry false, first timestamp preserved | T12, T24, T30 |
| CANCELLED | Cancel | TICKET_CANCELLED, no extra seat | T10 |
| CANCELLED | Admit | TICKET_CANCELLED, no admission | T14 |

### Non-functional evidence

T17 releases two independently connected writers from a barrier before they compete for one remaining seat. T21 seeds 1,000 tickets, warms the roster once and times 30 complete service calls. The p95 is sample 29 of the sorted values. T18 closes and reopens the database across four process executions. T26 injects a controlled failure before commit. T22 checks the data minimization policy at the schema boundary.

T24 applies the same simultaneous-start method to a single ticket at admission. T30 loads a synthetic SQL dump produced by the step-3 command line and presents the old ticket to the final release.

The report retains observed values for each case, a coverage breakdown and the scope of the performance result. A mismatch between an oracle and implementation is recorded in the defect log with severity, discovery method, fix and a regression check.
