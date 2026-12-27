BEGIN;
-- Referensi fitur (3 x 2 x 512 float32 = 12288 byte) untuk pengenalan live.
-- Tidak menyimpan foto mentah.
CREATE TABLE IF NOT EXISTS face_profiles (
    student_id bigint PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
    embedding bytea NOT NULL CHECK (octet_length(embedding) = 12288),
    sample_count integer NOT NULL CHECK (sample_count >= 1),
    pipeline_version text NOT NULL CHECK (btrim(pipeline_version) <> ''),
    consent_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    enrolled_by bigint REFERENCES accounts(id)
);
COMMIT;
