-- Portable schema: PostgreSQL production adapter and SQLite local simulation.
-- Each run uses a fresh namespace/file, all data is fictional.
CREATE TABLE IF NOT EXISTS customers (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, language TEXT NOT NULL,
  do_not_call INTEGER NOT NULL DEFAULT 0 CHECK (do_not_call IN (0,1))
);
CREATE TABLE IF NOT EXISTS technicians (
  id TEXT PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS visits (
  id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
  service_date TEXT NOT NULL, status TEXT NOT NULL, appliance TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS waiting_list (
  id TEXT PRIMARY KEY, customer_id TEXT NOT NULL UNIQUE REFERENCES customers(id),
  requested_slot TEXT NOT NULL, priority INTEGER NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK(status IN ('WAITING','ASSIGNED'))
);
CREATE TABLE IF NOT EXISTS call_responses (
  event_id TEXT PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits(id),
  attempt INTEGER NOT NULL, raw_response TEXT, response_code TEXT NOT NULL,
  recorded_at TEXT NOT NULL, UNIQUE(visit_id,attempt)
);
CREATE TABLE IF NOT EXISTS schedule (
  technician_id TEXT NOT NULL REFERENCES technicians(id),
  service_date TEXT NOT NULL, slot TEXT NOT NULL,
  visit_id TEXT NOT NULL UNIQUE REFERENCES visits(id),
  status TEXT NOT NULL CHECK(status IN ('BOOKED','CONFIRMED','HOLD','WAITLIST_ASSIGNED')),
  PRIMARY KEY(technician_id,service_date,slot)
);
CREATE INDEX IF NOT EXISTS ix_schedule_date ON schedule(service_date,technician_id,slot);
CREATE TABLE IF NOT EXISTS decisions (
  visit_id TEXT PRIMARY KEY REFERENCES visits(id), action TEXT NOT NULL,
  reason TEXT NOT NULL, human_required INTEGER NOT NULL CHECK(human_required IN (0,1)),
  detail_json TEXT NOT NULL
);
