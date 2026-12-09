CREATE TABLE IF NOT EXISTS courses (
    code        TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    instructor  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS timetable_entries (
    id           SERIAL PRIMARY KEY,
    course_code  TEXT     NOT NULL REFERENCES courses(code) ON DELETE CASCADE,
    day_of_week  SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    start_time   TIME     NOT NULL,
    end_time     TIME     NOT NULL,
    room         TEXT     NOT NULL,
    CHECK (end_time > start_time)
);

CREATE TABLE IF NOT EXISTS assignments (
    id           TEXT PRIMARY KEY,
    course_code  TEXT        NOT NULL REFERENCES courses(code) ON DELETE CASCADE,
    title        TEXT        NOT NULL,
    due_at       TIMESTAMPTZ NOT NULL,
    status       TEXT        NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'submitted'))
);