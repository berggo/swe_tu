BEGIN TRANSACTION;
CREATE TABLE admission (
    ticket_id INTEGER PRIMARY KEY REFERENCES ticket(ticket_id),
    admitted_at TEXT NOT NULL
);
INSERT INTO "admission" VALUES(1,'2026-11-29T15:15:42Z');
CREATE TABLE event (
    event_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 80),
    capacity INTEGER NOT NULL CHECK (typeof(capacity) = 'integer' AND capacity BETWEEN 1 AND 1000)
);
INSERT INTO "event" VALUES(1,'Baseline workshop',2);
CREATE TABLE ticket (
    ticket_id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL REFERENCES event(event_id),
    holder TEXT NOT NULL CHECK (instr(holder, char(0)) = 0 AND holder GLOB 'H-[0-9][0-9][0-9][0-9]'),
    cancelled_at TEXT
);
INSERT INTO "ticket" VALUES(1,1,'H-0001',NULL);
CREATE UNIQUE INDEX active_holder
ON ticket(event_id, holder) WHERE cancelled_at IS NULL;
CREATE INDEX ticket_by_event ON ticket(event_id, ticket_id);
CREATE TRIGGER reject_admission_after_cancellation
BEFORE INSERT ON admission
WHEN (SELECT cancelled_at FROM ticket WHERE ticket_id = NEW.ticket_id) IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'cancelled ticket');
END;
CREATE TRIGGER reject_cancellation_after_admission
BEFORE UPDATE OF cancelled_at ON ticket
WHEN NEW.cancelled_at IS NOT NULL AND EXISTS
    (SELECT 1 FROM admission WHERE ticket_id = NEW.ticket_id)
BEGIN
    SELECT RAISE(ABORT, 'admitted ticket');
END;
CREATE VIEW ticket_view AS
SELECT t.event_id, t.ticket_id, t.holder,
       CASE WHEN t.cancelled_at IS NOT NULL THEN 'CANCELLED'
            WHEN a.ticket_id IS NOT NULL THEN 'ADMITTED'
            ELSE 'ISSUED' END AS state,
       a.admitted_at
FROM ticket AS t LEFT JOIN admission AS a ON a.ticket_id = t.ticket_id;
COMMIT;
