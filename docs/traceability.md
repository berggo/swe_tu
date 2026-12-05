# Requirements traceability

The forward table links the release specification to the use cases, design, implementation and verified cases. Diagram IDs refer to [design.md](design.md) and [models.pdf](models.pdf). Test IDs resolve to methods, inputs, expected outcomes, observations and status in [test-results.csv](test-results.csv).

| Requirement | Priority | Use cases | Design element and class | Implementation | Cases |
| --- | --- | --- | --- | --- | --- |
| FR-01 · Open event | Must | UC-01 | S1, C1 / Desk, A1 / Rules | src/rules.py: event_details, src/service.py: Desk.create | T01, T02, T18, T25 |
| FR-02 · Allocate within capacity | Must | UC-02 | S2, E2 / Event and Ticket, C1 / Desk and Store | src/service.py: Desk.issue, src/rules.py: holder_code, src/schema.sql | T03, T04, T05, T06, T16, T17, T18, T20, T28, T29 |
| FR-03 · One active ticket per holder and event | Must | UC-02, UC-03 | S2, S3, E2 / Ticket, C1 / Desk | src/service.py: Desk.issue and cancel, src/schema.sql: active_holder | T06, T07, T08, T28 |
| FR-04 · Cancel only unused, event-scoped tickets | Must | UC-03, UC-04 | ST1, S3, S4, C1 / Desk | src/service.py: Desk.cancel and _ticket, src/schema.sql: ticket_view | T08, T09, T10, T13, T14, T27 |
| FR-05 · First entry and event isolation | Must | UC-04, UC-03 | ST1, S4, E2 / Admission, C1 / Desk | src/service.py: Desk.admit and _ticket, src/schema.sql: admission | T09, T11, T12, T13, T14, T18, T24, T30 |
| FR-06 · Ordered roster and reconciled counts | Must | UC-05 | S5, D1, E2 / Ticket and Admission, C1 / Desk | src/service.py: Desk.roster, src/schema.sql: ticket_view | T05, T08, T15, T16, T18, T21, T25, T26 |
| FR-07 · Repeat decision with original time | Must | UC-04 | ST1 self-transition, S4 repeat branch, E2 / Admission, C1 / Desk | src/service.py: Desk.admit, src/cli.py: main | T12, T24, T30 |
| NFR-01 · Persistence and rollback | Must | UC-01–05 | A1, C1 / Store, S1–S5 | src/store.py: Store.transaction and close, src/cli.py: main | T18, T26, T30 |
| NFR-02 · Concurrency integrity | Must | UC-02, UC-04 | S2, S4, C1 / Desk and Store, E2 / Admission | src/store.py: Store.transaction, src/service.py: Desk.issue and admit | T17, T24 |
| NFR-03 · Roster p95 within budget | Must | UC-05 | S5, E2 / Ticket, C1 / Desk | src/service.py: Desk.roster, src/schema.sql: ticket_by_event | T21 |
| NFR-04 · Holder data minimization | Must | UC-02, UC-05 | D1, E2 / Ticket, A1 / Rules, C1 / DomainError | src/rules.py: holder_code, src/schema.sql: ticket, src/cli.py: main | T03, T04, T20, T22, T29 |
| NFR-05 · CLI help and result contract | Must | UC-01–05 | U1, A1 / CLI, C1 / DomainError, S1–S5 | src/cli.py: parser, positive_id and main, src/__main__.py | T18, T19, T20, T23, T27, T28, T30 |
| FR-08 · Filtered roster | Should | UC-05 extension | S5 / Desk.roster (proposed filter) | Deferred / no module | No test |
| FR-09 · CSV export | Could | UC-05 extension | A1 / CLI (proposed export adapter) | Deferred / no module | No test |
| FR-10 · Payments and refunds | Won’t | Outside U1 | Outside the free-workshop design | Deferred / no module | No test |

## Reverse lookup

| Test | Requirement IDs | Test | Requirement IDs |
| --- | --- | --- | --- |
| T01 | FR-01 | T16 | FR-02 FR-06 |
| T02 | FR-01 | T17 | FR-02 NFR-02 |
| T03 | FR-02 NFR-04 | T18 | FR-01 FR-02 FR-05 FR-06 NFR-01 NFR-05 |
| T04 | FR-02 NFR-04 | T19 | NFR-05 |
| T05 | FR-02 FR-06 | T20 | FR-02 NFR-04 NFR-05 |
| T06 | FR-02 FR-03 | T21 | FR-06 NFR-03 |
| T07 | FR-03 | T22 | NFR-04 |
| T08 | FR-03 FR-04 FR-06 | T23 | NFR-05 |
| T09 | FR-04 FR-05 | T24 | FR-05 FR-07 NFR-02 |
| T10 | FR-04 | T25 | FR-01 FR-06 |
| T11 | FR-05 | T26 | NFR-01 FR-06 |
| T12 | FR-05 FR-07 | T27 | FR-04 NFR-05 |
| T13 | FR-04 FR-05 | T28 | FR-02 FR-03 NFR-05 |
| T14 | FR-04 FR-05 | T29 | FR-02 NFR-04 |
| T15 | FR-06 | T30 | FR-05 FR-07 NFR-01 NFR-05 |

## Gaps at release

12 of 12 Must requirements trace through a use case, diagram, implementation element and passing case. All 30 executed cases have at least one requirement. FR-08, FR-09 and FR-10 are the only requirements without tests. Their feature status appears in the requirements specification.
