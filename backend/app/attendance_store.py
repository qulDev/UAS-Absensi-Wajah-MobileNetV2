"""Aturan pencatatan satu kali per hari kalender WITA."""
from datetime import datetime, time, timedelta, timezone

from psycopg import sql

WITA = timezone(timedelta(hours=8), "WITA")


def local_day(instant):
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("Waktu harus memiliki zona waktu.")
    return instant.astimezone(WITA).date()


def day_bounds(day):
    start = datetime.combine(day, time.min, tzinfo=WITA)
    return start, start + timedelta(days=1)


def record_daily(db, student_id, recorded_at, confidence, *, demo=False):
    """Panggil dalam transaksi. Tabel riil hanya dipakai oleh tes terisolasi saat ini."""
    start, end = day_bounds(local_day(recorded_at))
    table = sql.Identifier("demo_attendance" if demo else "attendance")
    inserted = db.execute(sql.SQL("""
        INSERT INTO {} (student_id, recorded_at, confidence)
        VALUES (%s, %s, %s)
        ON CONFLICT (student_id, ((recorded_at AT TIME ZONE 'Asia/Makassar')::date))
        DO NOTHING RETURNING recorded_at
    """).format(table), (student_id, recorded_at, confidence)).fetchone()
    if inserted is not None:
        return "hadir", inserted[0]
    existing = db.execute(sql.SQL("""
        SELECT recorded_at FROM {} WHERE student_id = %s
            AND recorded_at >= %s AND recorded_at < %s
    """).format(table), (student_id, start, end)).fetchone()
    if existing is None:
        raise RuntimeError("Catatan konflik tidak tersedia.")
    return "sudah_absen", existing[0]

