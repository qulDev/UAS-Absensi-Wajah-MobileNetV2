"use client";
import { useEffect, useRef, useState } from "react";
import { accountRequest, errorMessage, validToken } from "../client";

export default function ActivationPage() {
  const token = useRef("");
  const initialized = useRef(false);
  const pending = useRef(false);
  const [ready, setReady] = useState(false);
  const [purpose, setPurpose] = useState<"activate" | "reset">("activate");
  const [valid, setValid] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;
    const url = new URL(window.location.href);
    token.current = url.hash.slice(1);
    const requested = url.searchParams.get("purpose");
    setPurpose(requested === "reset" ? "reset" : "activate");
    setValid(validToken(token.current) && (requested === null || requested === "reset"));
    window.history.replaceState(window.history.state, "", url.pathname);
    setReady(true);
  }, []);
  return <section className="account-single">
    <h1>{purpose === "reset" ? "Atur ulang sandi" : "Aktivasi akun"}</h1>
    {!ready ? <p role="status">Memeriksa tautan…</p> : done ? <div role="status"><p>Sandi berhasil disimpan. Silakan masuk.</p><a href="/masuk" className="account-primary">Buka halaman masuk</a></div> :
      !valid ? <div><p role="alert">Tautan tidak valid. Buka kembali tautan pribadi dari admin.</p><a href="/masuk">Kembali ke halaman masuk</a></div> :
      <form className="account-form" onSubmit={async event => {
        event.preventDefault();
        if (pending.current) return;
        const data = new FormData(event.currentTarget);
        const password = String(data.get("password") ?? "");
        if (password !== data.get("confirmation")) {setError("Kedua sandi harus sama."); return;}
        pending.current = true; setBusy(true); setError("");
        try {
          const result = await accountRequest("auth/" + purpose, { token: token.current, password });
          if (!result || typeof result !== "object" || !("ok" in result) || result.ok !== true) throw new Error();
          token.current = ""; setDone(true);
        } catch (cause) { setError(errorMessage(cause)); }
        finally {pending.current = false; setBusy(false);}
      }}>
        <p>Gunakan sandi unik dengan minimal 15 karakter.</p>
        <label>Sandi baru<input type="password" name="password" autoComplete="new-password" minLength={15} maxLength={128} required disabled={busy}/></label>
        <label>Ulangi sandi<input type="password" name="confirmation" autoComplete="new-password" minLength={15} maxLength={128} required disabled={busy}/></label>
        {error && <p role="alert" className="account-error">{error}</p>}
        <button className="account-primary" disabled={busy}>{busy ? "Menyimpan…" : "Simpan sandi"}</button>
      </form>}
  </section>;
}
