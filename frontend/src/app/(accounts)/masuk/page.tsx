"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import { ArrowLeft, KeyRound, ShieldCheck } from "lucide-react";
import { accountRequest, errorMessage, homeFor, isAccount, type Role } from "../client";

export default function LoginPage() {
  const [role, setRole] = useState<Role>("admin");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const pending = useRef(false);

  return (
    <section className="account-login">
      <aside className="account-intro">
        <ShieldCheck size={46} strokeWidth={1.35} aria-hidden="true" />
        <h1>Portal kelola admin</h1>
        <p>
          Khusus admin untuk mengelola mahasiswa, mendaftarkan wajah MobileNetV2, dan melihat rekap kehadiran.
          Mahasiswa langsung absen di halaman utama tanpa perlu login.
        </p>
        <Link href="/" className="account-intro-link">
          <ArrowLeft size={16} aria-hidden="true" /> Kembali ke Absensi Wajah
        </Link>
      </aside>

      <form
        className="account-form"
        onSubmit={async (event) => {
          event.preventDefault();
          if (pending.current) return;
          pending.current = true;
          setBusy(true);
          setError("");
          const data = new FormData(event.currentTarget);
          try {
            const account = await accountRequest("auth/login", {
              role,
              identifier: String(data.get("identifier") ?? "").trim(),
              password: String(data.get("password") ?? ""),
            });
            if (!isAccount(account)) throw new Error();
            window.location.replace(homeFor(account.role));
          } catch (cause) {
            setError(errorMessage(cause));
            pending.current = false;
            setBusy(false);
          }
        }}
      >
        <h2>{role === "admin" ? "Masuk ke akun admin" : "Masuk ke akun mahasiswa"}</h2>
        <p className="account-note">
          {role === "admin"
            ? "Gunakan nama akun dan sandi admin yang dibuat pada server."
            : "Khusus mahasiswa yang sudah mengaktifkan akun dari undangan admin."}
        </p>

        <label>
          {role === "admin" ? "Nama akun admin" : "NIM"}
          <input key={role} name="identifier" autoComplete="username" required maxLength={100} disabled={busy} />
        </label>
        <label>
          Sandi
          <input name="password" type="password" autoComplete="current-password" required maxLength={128} disabled={busy} />
        </label>
        {error && (
          <p className="account-error" role="alert">
            {error}
          </p>
        )}
        <button className="account-primary" disabled={busy}>
          <KeyRound size={18} aria-hidden="true" />
          {busy ? "Memeriksa…" : role === "admin" ? "Masuk sebagai admin" : "Masuk sebagai mahasiswa"}
        </button>

        <button
          type="button"
          className="account-role-switch"
          disabled={busy}
          onClick={() => {
            setRole(role === "admin" ? "student" : "admin");
            setError("");
          }}
        >
          {role === "admin"
            ? "Punya akun mahasiswa? Masuk untuk lihat riwayat pribadi"
            : "Kembali ke login admin"}
        </button>
      </form>
    </section>
  );
}
