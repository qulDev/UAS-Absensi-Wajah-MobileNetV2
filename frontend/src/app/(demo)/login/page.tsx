"use client";

import { useState } from "react";
import { KeyRound, ShieldCheck } from "lucide-react";
import { api } from "../api";

export default function Login() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <section className="station-content">
    <div className="viewfinder"><ShieldCheck size={120} strokeWidth={1} className="camera-placeholder" /></div>
    <form method="post" className="stack" onSubmit={async event => {
      event.preventDefault();
      const password = new FormData(event.currentTarget).get("password");
      setBusy(true);
      setError("");
      try {
        await api("login", { password });
        location.replace("/students");
      } catch (e) {
        setError((e as Error).message);
        setBusy(false);
      }
    }}>
      <h1>Masuk sebagai admin</h1>
      <p>Buat undangan mahasiswa contoh dan tinjau hasil simulasi pendaftaran.</p>
      <label>Sandi operator<input name="password" type="password" autoComplete="current-password" required /></label>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy} className="primary"><KeyRound size={18} />{busy ? "Memeriksa…" : "Masuk"}</button>
      <a href="/register">Lanjutkan sesi mahasiswa</a>
    </form>
  </section>;
}
