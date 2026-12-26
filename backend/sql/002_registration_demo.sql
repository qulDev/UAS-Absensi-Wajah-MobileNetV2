BEGIN;

-- Hanya mahasiswa sintetis yang dibuat oleh API simulasi.
CREATE TABLE IF NOT EXISTS demo_students (
    student_id bigint PRIMARY KEY REFERENCES students(id),
    code text UNIQUE NOT NULL
);

-- Satu undangan menghasilkan paling banyak satu sesi simulasi.
CREATE TABLE IF NOT EXISTS demo_enrollments (
    id uuid PRIMARY KEY,
    student_id bigint NOT NULL REFERENCES demo_students(student_id),
    token_hash text NOT NULL UNIQUE,
    session_hash text UNIQUE,
    status text NOT NULL CHECK (status IN (
        'diundang', 'menunggu_persetujuan', 'mengambil_sampel', 'verifikasi',
        'menunggu_admin', 'disetujui_demo', 'ditolak', 'dibatalkan', 'dicabut', 'kedaluwarsa'
    )),
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    redeemed_at timestamptz,
    consent_at timestamptz,
    consent_version text,
    sample_ids uuid[] NOT NULL DEFAULT '{}',
    attempts integer NOT NULL DEFAULT 0,
    decided_at timestamptz,
    created_by text NOT NULL DEFAULT 'operator_demo',
    decided_by text,
    CHECK (cardinality(sample_ids) <= 20),
    CHECK (cardinality(sample_ids) = 0 OR consent_at IS NOT NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS demo_one_open ON demo_enrollments(student_id)
    WHERE status IN ('diundang','menunggu_persetujuan','mengambil_sampel',
                     'verifikasi','menunggu_admin','disetujui_demo');
COMMIT;
