# Completed code review

The review covers the production modules, SQLite schema, automated tests and revised admission contract. Each item records the code or observation used to check it.

- [x] Checked entry points against the five use cases. README arguments match the parser. T18–T20 run a fresh process, and T28 checks the adapter’s result contract.
- [x] Followed duplicate and capacity checks from Desk.issue into the Store transaction. The writer lock is acquired before either read. T06 exercises full and partly full events. T17 produced one allocation per race over ten trials.
- [x] Checked event isolation for state changes. Desk._ticket filters by event_id and ticket_id in one query. T13 exercised both wrong-event calls and both unknown-ticket calls.
- [x] Compared the holder rule with the SQLite constraint. The schema accepted an embedded zero during exploratory review. D-01 records the fix. T04 and T29 check the service and storage boundaries separately.
- [x] Inspected parameter binding in every production SQL call with input values. The CLI’s command map is fixed and the storage-error response omits local paths and queries.
- [x] Traced transaction rollback and connection cleanup. Store.transaction rolls back on an exception. The CLI owns the connection and closes it through a context manager. T26 forces an exception after an insert, then reuses the store. D-03 records the matching diagram correction.
- [x] Compared Desk.admit with ST1 and S4. It reads the original time on a repeat and never writes a second admission. T12 changes the clock, T24 races two connections and T30 uses a database from step-3.
- [x] Reviewed the roster read and its oracle. The header and ordered rows are read under one transaction. T15 checks all three states, ordering, event isolation, row timestamps and totals.
- [x] Inspected the release record and coverage denominator. All 30 cases have observations and requirements. Coverage includes the untraced launcher in the denominator. The report describes the excluded subprocess and worker-thread execution.
- [x] Reconciled open issues and deferred work. The three logged defects are closed. No retention policy, external identity mapping or payment integration is claimed as an implemented feature.
