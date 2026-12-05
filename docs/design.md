# Analysis and design

## The desk and its operator

![U1. Use case diagram](models/use-cases.svg)

**U1 · System boundary.** The operator is the only direct actor. The organizer supplies the capacity and holder references outside the application, so issuing and admission can use a single trusted desktop interface.

| Use case | Trigger | Required outcome | Sequence |
| --- | --- | --- | --- |
| UC-01 Open event | An organizer confirms a workshop | A numbered event with fixed capacity | S1 |
| UC-02 Issue ticket | An eligible holder asks for a seat | One active ticket within the quota | S2 |
| UC-03 Cancel ticket | A holder withdraws before entry | One seat becomes available | S3 |
| UC-04 Admit arrival | A holder reaches the desk | A single first admission | S4 |
| UC-05 Read roster | An operator checks the desk totals | One consistent event snapshot | S5 |

Every use case assumes a writable local database for updates or an already initialized, accessible file for lookup. Ticket IDs and event IDs in the CLI are positive integers.

<!-- page -->

## Use cases in detail

### UC-01 · Open event

**Preconditions.** The organizer has supplied a title and seat limit. **Main flow.** (1) The operator enters both values. (2) The desk trims and validates the title, validates the capacity and inserts the event. (3) It returns the assigned event ID and capacity. **Alternatives.** An invalid title gives INVALID_TITLE. An out-of-range integer gives INVALID_CAPACITY. A malformed command is rejected by the argument parser. **Postconditions.** One empty event exists on success. A rejected request leaves the store unchanged.

### UC-02 · Issue ticket

**Preconditions.** The operator has an event ID and an organizer-issued holder code. **Main flow.** (1) Validate the code. (2) Lock for writing and locate the event. (3) Check the active holder, then the remaining quota. (4) Insert and return an issued ticket. **Alternatives.** INVALID_HOLDER for a malformed code, EVENT_NOT_FOUND for an unknown event, DUPLICATE_HOLDER for an active code, SOLD_OUT for a distinct holder at capacity. **Postconditions.** A successful issue increases active tickets by one. A rejection leaves ticket count unchanged.

### UC-03 · Cancel ticket

**Preconditions.** The operator has selected the event and a ticket ID. **Main flow.** (1) Read the event-scoped ticket under a write lock. (2) Confirm it is issued. (3) Record the cancellation time and return CANCELLED. **Alternatives.** TICKET_NOT_FOUND for an unknown or wrong-event ticket, TICKET_CANCELLED for a cancelled ticket, ALREADY_ADMITTED after entry. **Postconditions.** The original row remains in the roster and one seat is released only on success.

<!-- page -->

## Arrival and reporting

### UC-04 · Admit arrival

**Preconditions.** Staff have verified the guest outside the tool and selected the event. **Main flow.** (1) Enter the event and ticket IDs. (2) Find the ticket under a write lock. (3) For an issued ticket, insert the first UTC admission and commit. (4) Return ADMIT with allow_entry true. **Alternatives.** An admitted ticket returns REPEAT with allow_entry false and the first admission time. TICKET_CANCELLED and TICKET_NOT_FOUND deny all other inadmissible tickets. **Postconditions.** At most one entry exists for the ticket. Only the first response grants entry. A retry leaves the state, time and quota unchanged.

### UC-05 · Read roster

**Preconditions.** The operator has an event ID. **Main flow.** (1) Start one read transaction. (2) Fetch the event and its ordered ticket rows. (3) Derive active, admitted and available counts from those rows. (4) Return the event summary and roster together. **Alternatives.** An empty event returns zero rows and full availability. An unknown ID gives EVENT_NOT_FOUND. **Postconditions.** The result represents one database snapshot. Reading makes no business-state changes.

## Architecture

![A1. Layered architecture](models/architecture.svg)

**A1 · Dependencies.** The CLI opens and closes the Store (dashed dependency), dispatches to Desk and serializes each response. Desk owns transaction boundaries and calls pure rules that can run independently of SQLite.

<!-- page -->

## Concepts and lifecycle

![D1. Conceptual class diagram](models/domain.svg)

**D1 · Domain concepts.** An event allocates many tickets, each for one holder reference. A ticket records at most one admission, which gives first entry an independent, immutable business meaning.

![ST1. State machine for a ticket](models/ticket-state.svg)

**ST1 · Lifecycle.** Issuing creates the ticket. Cancellation and admission are mutually exclusive, and both states preserve ticket history. An admitted ticket can be presented again under FR-07. The self-transition returns the original time with entry permission false.

| State | Reserves a seat | Counts as attended | Permitted action |
| --- | --- | --- | --- |
| ISSUED | Yes | No | Cancel or admit |
| CANCELLED | No | No | A new issue may use the same holder code |
| ADMITTED | Yes | Yes | Repeat check returns the original time and denies entry |

The transition from no ticket to ISSUED is FR-02. Release of a seat is FR-04. Admission is FR-05. FR-03 applies to every active ticket, including one already admitted.

<!-- page -->

## Conceptual and logical data models

![E1. Conceptual ER diagram](models/er-concept.svg)

**E1 · Business relationships.** Every ticket has exactly one event. An admission belongs to one ticket and is optional for that ticket, which permits allocation before the guest arrives.

![E2. Logical ER diagram](models/er-logical.svg)

**E2 · Relational design.** A shared primary/foreign key on admission.ticket_id enforces one admission per ticket. The unique index on active (event_id, holder) releases that holder code only when the old ticket is cancelled.

### Normalization

The candidate key event_id determines title and capacity. Ticket_id determines event_id, holder and cancelled_at. Ticket_id determines admitted_at in admission. Each determinant is a candidate key of its base relation. Repeated holder codes in different events carry no attendee profile attributes. These dependencies satisfy 3NF. The partial unique index is a conditional business rule.

The ticket state is computed in a view from the admission and cancellation facts. Two database triggers also reject a conflicting admission or cancellation. Counts are derived on read. There are no persisted summary columns and no denormalization to reconcile after a failed write.

<!-- page -->

## Design classes and decisions

![C1. Design class diagram](models/design-classes.svg)

**C1 · Service Layer pattern.** Desk exposes the five use cases and holds one Store. The clock is injected so tests can verify exact UTC values and reproduce a replay at a later time. A plus marks a public member and a minus marks an internal member.

| Decision | Alternative considered | Reason and consequence |
| --- | --- | --- |
| SQLite with explicit transactions | CSV plus a lock file | A ticket insert and its capacity check must succeed together. SQLite supplies locking, rollback and keys in the standard runtime. A writer may briefly wait for another desk command. |
| A service that uses SQL in the transaction | A repository class per entity | One issue touches both the event quota and its tickets. Keeping those statements together makes the serial order visible and limits abstraction in a five-command application. |
| Derive ticket state from two facts | Store a mutable status and an independent scan counter | A unique admission row supplies the first scan time. Cancellation is recorded on the ticket. No separate counter can drift when an operator retries. |
| Opaque holder code | Store name and email | The organizer already owns the identity list. The operator can work with a short code, with external lookup when a guest loses it. |

<!-- page -->

## Allocation sequences

![S1. Open an event](models/seq-create.svg)

**S1 · UC-01.** Validation precedes the insert and the assigned ID is returned after the write commits. This lets subsequent commands address one event even when two titles match.

![S2. Issue a ticket](models/seq-issue.svg)

**S2 · UC-02.** A write transaction orders duplicate detection, capacity checking and insertion. The alternative fragments show why a duplicate holder at a full event receives a specific diagnosis.

<!-- page -->

## Ticket handling sequences

![S3. Cancel a ticket](models/seq-cancel.svg)

**S3 · UC-03.** Cancellation records a timestamp under the write lock. Invalid state and event lookups end the operation before the seat can be released.

![S4. Admit an arrival](models/seq-admit.svg)

**S4 · UC-04.** Only the issued branch writes an admission. The repeat branch returns the stored time and denies door entry under FR-07. A missing or cancelled ticket still yields a domain error.

<!-- page -->

## Roster sequence

![S5. Read the roster](models/seq-roster.svg)

**S5 · UC-05.** The event header and ticket rows share a single read transaction. Aggregating the returned rows avoids a second count that could disagree during a concurrent cancellation.

For a capacity-three event, an issued H-0001, an admitted H-0002 and a cancelled H-0003 produce two active tickets, one admission and one available seat. The three rows remain visible in ticket ID order. This example is an acceptance oracle for FR-06.

### Model sources

The twelve editable SVG files in docs/models are the diagram masters. Each contains its own labels, geometry and relationships. The PDF is the vector export of the same sources. S1 through S5 cover all five use cases.
