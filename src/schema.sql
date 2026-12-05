CREATE TABLE IF NOT EXISTS event (
    event_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 80),
    capacity INTEGER NOT NULL CHECK (typeof(capacity) = 'integer' AND capacity BETWEEN 1 AND 1000)
);

CREATE TABLE IF NOT EXISTS ticket (
    ticket_id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL REFERENCES event(event_id),
    holder TEXT NOT NULL CHECK (instr(holder, char(0)) = 0 AND holder GLOB 'H-[0-9][0-9][0-9][0-9]'),
    cancelled_at TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS active_holder
ON ticket(event_id, holder) WHERE cancelled_at IS NULL;

CREATE INDEX IF NOT EXISTS ticket_by_event ON ticket(event_id, ticket_id);

CREATE TABLE IF NOT EXISTS admission (
    ticket_id INTEGER PRIMARY KEY REFERENCES ticket(ticket_id),
    admitted_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS reject_admission_after_cancellation
BEFORE INSERT ON admission
WHEN (SELECT cancelled_at FROM ticket WHERE ticket_id = NEW.ticket_id) IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'cancelled ticket');
END;

CREATE TRIGGER IF NOT EXISTS reject_cancellation_after_admission
BEFORE UPDATE OF cancelled_at ON ticket
WHEN NEW.cancelled_at IS NOT NULL AND EXISTS
    (SELECT 1 FROM admission WHERE ticket_id = NEW.ticket_id)
BEGIN
    SELECT RAISE(ABORT, 'admitted ticket');
END;

CREATE VIEW IF NOT EXISTS ticket_view AS
SELECT t.event_id, t.ticket_id, t.holder,
       CASE WHEN t.cancelled_at IS NOT NULL THEN 'CANCELLED'
            WHEN a.ticket_id IS NOT NULL THEN 'ADMITTED'
            ELSE 'ISSUED' END AS state,
       a.admitted_at
FROM ticket AS t LEFT JOIN admission AS a ON a.ticket_id = t.ticket_id;
