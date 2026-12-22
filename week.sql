-- One fictional week. Times and hour budgets are expressed in minutes.
CREATE TABLE workers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    max_minutes INTEGER NOT NULL CHECK(max_minutes >= 0)
);
CREATE TABLE training (
    worker_id INTEGER REFERENCES workers(id),
    role TEXT NOT NULL,
    PRIMARY KEY (worker_id, role)
);
CREATE TABLE shifts (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    start INTEGER NOT NULL,
    finish INTEGER NOT NULL,
    role TEXT NOT NULL,
    worker_id INTEGER NOT NULL REFERENCES workers(id),
    revision INTEGER NOT NULL DEFAULT 0,
    CHECK (0 <= start AND start < finish AND finish <= 1440)
);
CREATE TABLE classes (
    worker_id INTEGER NOT NULL REFERENCES workers(id),
    day TEXT NOT NULL,
    start INTEGER NOT NULL,
    finish INTEGER NOT NULL,
    CHECK (0 <= start AND start < finish AND finish <= 1440)
);
CREATE TABLE changes (
    id INTEGER PRIMARY KEY,
    shift_id INTEGER NOT NULL REFERENCES shifts(id),
    old_worker INTEGER NOT NULL REFERENCES workers(id),
    new_worker INTEGER NOT NULL REFERENCES workers(id),
    changed_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Sample names and personal hour budgets. These are not employer policies.
INSERT INTO workers VALUES
    (1,'Alex',960), (2,'Maya',720), (3,'Sam',900), (4,'Ari',600),
    (5,'Jules',900), (6,'Noor',360), (7,'Kai',900);
INSERT INTO training VALUES
    (1,'Register'), (2,'Register'), (2,'Prep'), (3,'Register'),
    (4,'Register'), (5,'Prep'), (6,'Register'), (7,'Register'), (7,'Prep');
INSERT INTO shifts(id,day,start,finish,role,worker_id) VALUES
    (1,'Fri',17*60,20*60,'Register',1),
    (2,'Tue',11*60,15*60,'Prep',2),
    (3,'Wed',10*60,12*60,'Register',3),
    (4,'Fri',19*60,21*60,'Prep',7),
    (5,'Mon',9*60,13*60,'Register',6),
    (6,'Thu',12*60,15*60,'Prep',5);
INSERT INTO classes VALUES
    (4,'Fri',16*60,17*60+30),
    (3,'Fri',15*60,17*60);

-- Count work, excluding classes. Workers without any shifts have zero minutes.
CREATE VIEW workload AS
SELECT w.id, w.name, w.max_minutes,
       COALESCE(SUM(s.finish - s.start), 0) AS minutes
FROM workers w LEFT JOIN shifts s ON s.worker_id = w.id
GROUP BY w.id, w.name, w.max_minutes;

-- One list lets us use the same overlap check for work and classes.
CREATE VIEW busy AS
SELECT worker_id, day, start, finish, 'Already working' AS reason FROM shifts
UNION ALL
SELECT worker_id, day, start, finish, 'In class' FROM classes;
