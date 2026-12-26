"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { CameraOff, CheckCircle2, ScanFace, Square } from "lucide-react";
import { AdminNav } from "../admin-nav";
import { AttendanceClient, formatWita, resultLabels, ScanController, scenarios, type Scenario } from "./client";

export default function Attendance() {
  const controller = useMemo(() => new ScanController(new AttendanceClient()), []);
  const view = useSyncExternalStore(controller.subscribe, controller.snapshot, controller.snapshot);
  const [scenario, setScenario] = useState<Scenario>("dikenali");
  const reduced = useReducedMotion();
  const active = view.phase === "ready" || view.phase === "sending";
  const success = view.result?.status === "hadir" || view.result?.status === "sudah_absen";
  const result = view.result;
  const status = view.phase === "starting" ? "Membuka sesi…" :
    view.phase === "sending" ? "Memeriksa bingkai…" :
    view.phase === "stopping" ? "Menghentikan sesi…" :
    active ? "Siap menerima bingkai" : "Sesi belum aktif";

  useEffect(() => {
    const onVisibility = () => { if (document.hidden) void controller.stop(); };
    const onPageHide = () => { void controller.stop(); };
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", onPageHide);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", onPageHide);
      void controller.stop();
    };
  }, [controller]);

  useEffect(() => {
    if (!view.session) return;
    const expiry = window.setTimeout(() => void controller.stop("Waktu sesi berakhir. Mulai sesi baru."),
      view.session.expires_in * 1000);
    return () => window.clearTimeout(expiry);
  }, [controller, view.session]);

  return <>
    <AdminNav current="attendance" />
    <section className="scan-layout" aria-labelledby="scan-title">
      <div className="scan-terminal">
        <div className="scan-top">
          <span className={"scan-indicator" + (active ? " active" : "")}>{active ? "Sesi aktif" : "Sesi lokal"}</span>
          <span><CameraOff size={15} aria-hidden /> Kamera mati</span>
        </div>
        <div className="scan-window">
          <div className="scan-corners" aria-hidden="true" />
          {success ? <CheckCircle2 aria-hidden size={82} strokeWidth={1.2} /> : <ScanFace aria-hidden size={82} strokeWidth={1.2} />}
          <motion.div key={result?.status ?? view.phase} initial={reduced ? false : { opacity: .55 }} animate={{ opacity: 1 }}
            className="scan-window-text" role="status" aria-live="polite">
            <strong>{result ? resultLabels[result.status] : status}</strong>
            <span>{result?.message || "Bingkai sintetis dari server"}</span>
            {result && "name" in result && <span className="scan-person">{result.name} · {formatWita(result.recorded_at)}</span>}
          </motion.div>
        </div>
        <p className="scan-bottom">Tidak mengambil foto. Hasil hanya digunakan untuk simulasi.</p>
      </div>
      <div className="scan-controls stack">
        <h1 id="scan-title">Pemindaian absensi</h1>
        <p>Pilih kondisi contoh dan kirim bingkai secara manual. Server membutuhkan tiga hasil cocok berurutan untuk mencatat kehadiran contoh.</p>
        <label className="scan-field">Kondisi bingkai sintetis
          <select value={scenario} disabled={view.phase === "sending" || view.phase === "starting" || view.phase === "stopping"} onChange={e => setScenario(e.target.value as Scenario)}>
            {Object.entries(scenarios).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        {view.session && <div className="scan-session-info">
          <span>Kandidat contoh dari server</span><strong>{view.session.candidate_count}</strong>
          {view.session.candidate_count === 0 && <p>Belum ada mahasiswa contoh yang disetujui. <a href="/students">Kelola registrasi</a> sebelum menguji hasil Hadir.</p>}
        </div>}
        {view.error && <p role="alert">{view.error}</p>}
        {view.phase === "idle" ?
          <button className="primary" onClick={() => void controller.start()}>{view.error ? "Coba lagi" : "Mulai sesi pindai"}</button> :
          <div className="actions">
            <button className="primary" disabled={view.phase !== "ready"} onClick={() => void controller.scan(scenario)}>
              {view.phase === "sending" ? "Memeriksa…" : "Kirim bingkai contoh"}
            </button>
            <button disabled={view.phase === "stopping"} onClick={() => void controller.stop()}>
              <Square size={15} aria-hidden />{view.phase === "starting" ? "Batalkan" : "Hentikan sesi"}
            </button>
          </div>
        }
        <p className="scan-note">Jika koneksi terputus setelah pengiriman, periksa <a href="/history">riwayat contoh</a>. Penghentian sesi tidak menghapus catatan yang sudah diterima server.</p>
        <a href="/login">Masuk ulang sebagai admin</a>
      </div>
    </section>
  </>;
}
