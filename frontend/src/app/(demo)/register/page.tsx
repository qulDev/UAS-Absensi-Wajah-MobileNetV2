"use client";

import { useEffect, useRef, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { CheckCircle2, CircleX, MailOpen, Timer, ScanFace } from "lucide-react";
import { api, ApiError } from "../api";

type Session = {
  id: string; code: string; status: string; count: number; pose: string | null;
  expires_at: string; remaining?: number;
};
const current = "enrollments/current";
const titles: Record<string, string> = {
  menunggu_persetujuan: "Periksa undangan", verifikasi: "Verifikasi wajah",
  menunggu_admin: "Menunggu admin", disetujui_demo: "Simulasi disetujui",
  ditolak: "Perlu daftar ulang", dibatalkan: "Pendaftaran dibatalkan", dicabut: "Persetujuan dicabut",
};

function Guide({ count }: { count: number }) {
  const reduced = useReducedMotion();
  const [x, y] = [[0, 0], [-19, 0], [19, 0], [0, -16], [0, 16], [0, 0]][Math.floor(count / 4)];
  return <svg className="guide" aria-hidden viewBox="0 0 300 280" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round">
    <path d="M35 75V35H75 M225 35H265V75 M35 205V245H75 M225 245H265V205" />
    <ellipse cx="150" cy="138" rx="84" ry="106" strokeDasharray="3 7" opacity=".4" />
    <ellipse cx="150" cy="138" rx="70" ry="92" fill="#24473b" />
    <motion.g animate={{ x, y }} transition={{ duration: reduced ? 0 : 0.25 }}>
      <path d="M113 113q10-6 20 0 M167 113q10-6 20 0 M150 132v19l-6 4h12 M132 177q18 10 36 0" />
      <path d="M124 128v4 M176 128v4" strokeWidth="7" />
    </motion.g>
  </svg>;
}

export default function Register() {
  const [session, setSession] = useState<Session>();
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [agree, setAgree] = useState(false);
  const [sync, setSync] = useState(false);
  const [scenario, setScenario] = useState("ok");
  const started = useRef(false);
  const pending = useRef(false);
  const state = session?.status ?? "";
  const capture = state === "mengambil_sampel";
  const verify = state === "verifikasi";
  const waiting = state === "menunggu_admin";
  const consent = state === "menunggu_persetujuan";
  const done = state === "disetujui_demo";

  async function send(path = current, body?: object, method?: string) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await api<Session>(path, body, method, session?.id);
      if (session && result.id !== session.id) setAgree(false);
      setSession(result);
      setSync(false);
      if (result.status === "verifikasi" && result.remaining !== undefined) {
        setError("Wajah contoh tidak cocok. Sisa percobaan " + result.remaining + ".");
      }
    } catch (e) {
      const failure = e as ApiError;
      setError(failure.message);
      if (failure.status === 401) setSession(undefined);
      if (failure.status !== 422) setSync(true);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const token = location.hash.slice(1);
    if (token) {
      history.replaceState(history.state, "", location.pathname);
      void send("enrollments/redeem", { token });
    } else void send();
  }, []);

  useEffect(() => {
    if (!session || !(consent || capture || verify || waiting)) return;
    const timer = window.setTimeout(() => {
      setSync(true);
      setError("Waktu sesi berakhir. Periksa kembali status pendaftaran.");
    }, Math.max(0, Date.parse(session.expires_at) - Date.now()));
    return () => window.clearTimeout(timer);
  }, [session, consent, capture, verify, waiting]);

  const Icon = waiting ? Timer : done ? CheckCircle2 : !session || consent ? MailOpen : CircleX;
  return <section className="station-content">
    <div className="viewfinder">
      {session && (capture || verify) ? <Guide count={session.count} /> :
        <Icon className="camera-placeholder" size={110} strokeWidth={1.2} />}
      <span className="camera-state">{capture && session ? "Posisi " + (1 + Math.floor(session.count / 4)) + " dari 5" : "Simulasi tanpa kamera"}</span>
    </div>
    <div className="stack" aria-busy={busy}>
      {session && <strong>Mahasiswa contoh · {session.code}</strong>}
      <h1 aria-live="polite">{capture ? session?.pose : titles[state] ?? "Undangan registrasi"}</h1>
      {!session && !busy && <p>Buka tautan pribadi dari admin. Jika sudah pernah masuk, periksa sesi di browser ini.</p>}
      {consent && <>
        <p>Cocokkan kode dengan admin. Jika keliru, batalkan dan hubungi admin untuk bantuan manual.</p>
        <p>Simulasi menyimpan waktu persetujuan dan progres contoh. Sesi pengambilan berlaku 15 menit, tinjauan 24 jam. Riwayat demo tersimpan sampai data uji dibersihkan. Anda bisa membatalkan atau meminta admin mencabut persetujuan.</p>
        <label><input type="checkbox" checked={agree} onChange={e => setAgree(e.target.checked)} />Saya setuju mengikuti simulasi registrasi.</label>
      </>}
      {capture && session && <>
        <p>Ikuti panduan posisi pada ilustrasi. Tekan tombol satu kali untuk setiap sampel contoh.</p>
        <div aria-live="polite">
          <div className="line"><strong>{session.count} dari 20 sampel</strong><span>Posisi ini {session.count % 4}/4</span></div>
          <progress aria-label="Sampel diterima" value={session.count} max={20} />
        </div>
      </>}
      {verify && <p>Semua 20 sampel diterima. Gunakan satu sampel contoh baru untuk menguji kecocokan.</p>}
      {waiting && <p>Verifikasi contoh berhasil. Admin perlu memeriksa identitas sebelum menyetujui simulasi.</p>}
      {done && <p>Simulasi selesai. Profil nyata tetap nonaktif. Hubungi admin untuk mencabut persetujuan.</p>}
      {["ditolak", "dibatalkan", "dicabut"].includes(state) && <p>Hubungi admin untuk mendapatkan undangan baru.</p>}
      {error && <p role="alert">{error}</p>}
      {busy && <p role="status">Memproses…</p>}
      {sync || !session || waiting || done ?
        <button className="primary" disabled={busy} onClick={() => send()}>{error ? "Coba lagi" : "Periksa status"}</button> :
        (consent || capture || verify) && <>
          <button className="primary" disabled={busy || (consent && !agree)} onClick={() => {
            if (scenario === "izin") {
              setError("Izin kamera ditolak dalam simulasi. Pilih kondisi normal dan coba lagi.");
            } else if (consent) void send(current + "/consent", { accepted: agree, version: "demo-v1" });
            else if (capture) void send(current + "/samples", { request_id: crypto.randomUUID(), result: scenario });
            else void send(current + "/verify", { result: scenario });
            setScenario("ok");
          }}><ScanFace size={20} />{consent ? "Mulai simulasi" : capture ? "Ambil satu sampel" : "Verifikasi sampel baru"}</button>
          <label>Kondisi simulasi
            <select disabled={busy} value={scenario} onChange={e => setScenario(e.target.value)}>
              <option value="ok">Normal</option>
              {consent && <option value="izin">Izin kamera ditolak</option>}
              {capture && <><option value="buram">Sampel buram</option><option value="kosong">Tanpa wajah</option><option value="ganda">Banyak wajah</option></>}
              {verify && <option value="gagal">Wajah tidak cocok</option>}
            </select>
          </label>
        </>}
      {!sync && (consent || capture || verify || waiting) &&
        <button disabled={busy} onClick={() => send(current, undefined, "DELETE")}>Batalkan pendaftaran</button>}
    </div>
  </section>;
}
