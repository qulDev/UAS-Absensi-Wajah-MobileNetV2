BEGIN;
-- Simulasi akun lokal. Tidak menyimpan foto, embedding atau profil aktif.
CREATE TABLE IF NOT EXISTS mobile_enrollment_demo (
    account_id bigint PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    id uuid UNIQUE NOT NULL,
    status text NOT NULL CHECK (status IN ('diundang','menunggu_persetujuan','mengambil_sampel',
        'verifikasi','menunggu_admin','disetujui_demo','ditolak','dibatalkan')),
    expires_at timestamptz NOT NULL,
    token_hash text,
    consent_at timestamptz,
    sample_ids uuid[] NOT NULL DEFAULT '{}',
    verify_ids uuid[] NOT NULL DEFAULT '{}',
    decided_at timestamptz,
    decided_by bigint REFERENCES accounts(id),
    CHECK (cardinality(sample_ids) <= 20 AND cardinality(verify_ids) <= 3),
    CHECK ((status = 'diundang') = (token_hash IS NOT NULL))
);
COMMIT;
