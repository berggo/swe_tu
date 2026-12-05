# Workshop admission requirements

## Purpose and scope

At a free workshop, the number of tickets allocated and the number of people through the door answer different questions. DoorLedger maintains both from one local SQLite file. A desk operator opens an event, issues tickets against its capacity, withdraws unused tickets, admits arrivals and reads the roster. A ticket is an internal desk record identified by a number. Its holder supplies a short reference from the organizer’s separate list.

**Release boundary.** This specification covers one trusted desk on one computer. Multiple local processes may open the same file. Payments, public self-service, identity checks, physical turnstiles and communication with attendees are outside the core.

| Stakeholder | Interest and decision |
| --- | --- |
| Workshop organizer | Sets the fixed capacity and assigns holder references before guests arrive. Needs the remaining seats. |
| Desk operator | Uses all five commands. Needs a clear admission decision and an accurate cancellation history. |
| Attendee | Expects a reserved seat and a single admission. Interacts with the operator. |
| Venue coordinator | Uses the operator’s admitted count for attendance reporting. Does not operate the application. |

### Working vocabulary

A ticket is **issued** until it is admitted or cancelled. **Active** includes issued and admitted tickets. **Available** equals event capacity minus active tickets. A cancellation preserves the original record. A new issue always gets a fresh ticket ID. An **admission** records the single first entry in UTC.

### Priority convention

Must is a release gate. Should is the first candidate for the next iteration. Could is optional. Won’t identifies an explicitly excluded requirement for this release. IDs are stable across revisions.

<!-- page -->

## Functional requirements and acceptance

| ID / priority | Required behavior and acceptance example |
| --- | --- |
| FR-01 · Must | The desk shall create an event with a trimmed, printable, single-line title of 1–80 characters and an integer capacity of 1–1,000. Accept both endpoints and return a new positive event ID. Reject blank or overlength titles and capacities 0 and 1,001 before writing an event. |
| FR-02 · Must | The desk shall issue one numbered ticket for an existing event and a holder code of the form H- plus four ASCII digits. The last seat is issuable. A further distinct holder receives SOLD_OUT. A failed issue creates zero tickets. |
| FR-03 · Must | At most one active ticket shall exist per event and holder. A repeated holder receives DUPLICATE_HOLDER even when the event is full. The same holder can use another event, or obtain a fresh ticket ID after cancellation. |
| FR-04 · Must | Only an issued ticket in the selected event shall be cancellable. Cancellation releases exactly one seat. A repeated cancellation gives TICKET_CANCELLED. Cancelling an admitted ticket gives ALREADY_ADMITTED. Unknown or wrong-event ticket IDs give TICKET_NOT_FOUND. |
| FR-05 · Must | Admission shall require an issued ticket belonging to the selected event. First entry returns ADMIT, permission to enter, and a UTC timestamp. A cancelled ticket gives TICKET_CANCELLED. A wrong-event or unknown ID gives TICKET_NOT_FOUND. A repeated use never grants another entry. FR-07 specifies the repeat response. |
| FR-06 · Must | The desk shall show every ticket for one event, including cancelled tickets, in ascending ticket ID order, with holder code, state and first admission time where applicable. A capacity-three event with one ticket in each state has two active, one admitted and one available. An unknown event gives EVENT_NOT_FOUND. |
| FR-07 · Must | For a ticket already admitted in the selected event, the desk shall return exit 0 with outcome REPEAT, allow_entry false and the original UTC admission time. A second attempt, including a competing local command, leaves exactly one admission and exactly one positive door decision. CR-01 adds this rule to the baseline. |

<!-- page -->

## Quality requirements and release boundary

| ID / priority | Measurable acceptance criterion |
| --- | --- |
| NFR-01 · Must | A committed event, ticket and admission shall survive closing the program. A fresh CLI process viewing the same on-disk file shall report the same ticket, state and timestamp. A failed write shall leave the pre-command state intact. |
| NFR-02 · Must | For ten trials with two independently connected local writers attempting the last seat for different holders, exactly one shall obtain a ticket in each trial. The other shall receive SOLD_OUT. Each resulting roster shall contain one active ticket. |
| NFR-03 · Must | On the recorded reference environment, the nearest-rank p95 for 30 warm service-level roster reads on one event with 1,000 tickets shall be at most 250 ms. Measure materialized rows and counts, excluding fixture setup, process launch, JSON output and terminal rendering. |
| NFR-04 · Must | The ticket-holder field shall accept only the six-character desk code. The store shall have zero attendee name, email, phone or address fields. Invalid holder input shall result in an error that does not echo its value. |
| NFR-05 · Must | All five commands shall provide local help with exit 0. A business-rule failure shall return exit 2, empty stdout and one JSON object on stderr with error and message. A successful command shall emit one JSON object on stdout and exit 0. |

| ID / priority | Extension and release status |
| --- | --- |
| FR-08 · Should | Add a state filter to the roster, keeping event-level totals intact. Deferred until operators need shorter lists. |
| FR-09 · Could | Export the selected event’s roster as UTF-8 CSV for the organizer. Deferred. |
| FR-10 · Won’t | Accept ticket payments and issue refunds. Excluded from the free-workshop release. |

<!-- page -->

## Assumptions, constraints and open issues

| Record | Decision and justification |
| --- | --- |
| A1 · Capacity | A seat remains occupied after entry. There is no exit scan or re-entry at a single-session workshop. |
| A2 · Identity | The organizer owns the offline link between a holder code and a person. The code is case-sensitive and has no leading or trailing whitespace. A numeric ticket ID is a desk lookup key. |
| A3 · Authority | One trusted OS account controls the local file. Desk staff verify identity outside the tool. A printed ticket ID alone does not authenticate an attendee. |
| A4 · Error precedence | Validate holder format, find the event, check active holder, then test capacity. For admission or cancellation, look up the (event, ticket) pair before inspecting state. This avoids disclosing the other event and gives consistent operator instructions. |
| C1 · Deployment | Run on a local filesystem with Python 3.10+ and its standard SQLite module. Each command opens the named file and closes it on completion. |
| C2 · Time | Store UTC at one-second resolution. The machine clock is assumed to be set correctly. Cross-device clock reconciliation is outside scope. |
| O1 · Retention | The organizer still needs to choose a retention period for local files. Automatic expiry is deferred because deleting attendance changes historical rosters. |
| O2 · Filtering | An operator trial could determine whether a state filter is worth prioritizing over CSV export. Neither extension gates this release. |

## Appendix A — existing systems

**pretix.** Its check-in guide distinguishes a first entry, a previously used ticket and other rejection reasons. The used-ticket screen includes the first scan time. Its quota API describes bounded ticket pools. This informed FR-02 and FR-05. One event quota is sufficient for the workshop. The first-entry timestamp also gives a concrete option for improving repeat handling. [pretixSCAN guide](https://docs.pretix.eu/guides/pretixscan/android/) · [Quota reference](https://docs.pretix.eu/dev/api/resources/quotas.html)

**Humanitix.** Its host guide describes manual lookup as well as scanning and asks staff to prepare for cancellations, wrong-event tickets and repeated use. This motivated the explicit event argument and alternative paths in FR-04 and FR-05. A desk-issued code keeps names out of the application and a local command supports rehearsal. [Humanitix host guide](https://help.humanitix.com/en/articles/8896580-get-ready-to-check-in-your-event)

Method: comparison of public operator documentation, reviewed 29 November 2026. No interviews or live venue observations were used.
