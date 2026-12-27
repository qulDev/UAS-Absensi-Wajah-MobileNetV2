"""Buat akun admin awal secara interaktif, tanpa sandi bawaan."""
from getpass import getpass

import psycopg
from .accounts import open_database, password_hash


def main():
    username = input("Nama akun admin: ").strip().lower()
    if not username or len(username) > 100:
        raise SystemExit("Nama akun tidak valid.")
    password = getpass("Sandi (15–128 karakter): ")
    if password != getpass("Ulangi sandi: "):
        raise SystemExit("Sandi berbeda.")
    try:
        encoded = password_hash(password)
        with open_database() as db:
            db.execute("INSERT INTO accounts(role,username,password_hash,status) VALUES ('admin',%s,%s,'active')",
                       (username, encoded))
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except psycopg.Error:
        raise SystemExit("Akun tidak dapat dibuat. Periksa koneksi, migrasi dan nama akun.") from None
    print("Akun admin berhasil dibuat.")


if __name__ == "__main__":
    main()
