BEGIN;
-- Simulasi tidak dapat menulis ke tabel attendance.
CREATE TABLE IF NOT EXISTS demo_attendance (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id bigint NOT NULL REFERENCES demo_students(student_id),
    recorded_at timestamptz NOT NULL,
    confidence real NOT NULL CHECK (confidence BETWEEN 0 AND 1)
);

CREATE UNIQUE INDEX IF NOT EXISTS demo_attendance_student_day
    ON demo_attendance (student_id, ((recorded_at AT TIME ZONE 'Asia/Makassar')::date));
COMMIT;
