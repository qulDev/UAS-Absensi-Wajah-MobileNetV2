BEGIN;
CREATE TABLE IF NOT EXISTS students (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nim text NOT NULL UNIQUE CHECK (btrim(nim) <> ''),
    name text NOT NULL CHECK (btrim(name) <> '')
);

CREATE TABLE IF NOT EXISTS attendance (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id bigint NOT NULL REFERENCES students(id),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    confidence real NOT NULL CHECK (confidence BETWEEN 0 AND 1)
);

CREATE UNIQUE INDEX IF NOT EXISTS attendance_student_day
    ON attendance (student_id, ((recorded_at AT TIME ZONE 'Asia/Makassar')::date));
COMMIT;
