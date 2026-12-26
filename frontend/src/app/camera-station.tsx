"use client";

import { Camera, CameraOff, ScanFace, ShieldCheck, Wifi } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { useCallback, useEffect, useRef, useState } from "react";

type CameraState = "idle" | "starting" | "live" | "error";

function explainCameraError(error: unknown) {
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError" || error.name === "SecurityError")
      return "Izin kamera ditolak. Izinkan kamera di pengaturan situs, lalu coba lagi.";
    if (error.name === "NotFoundError")
      return "Kamera tidak ditemukan. Sambungkan kamera, lalu coba lagi.";
    if (error.name === "NotReadableError")
      return "Kamera tidak bisa dibuka. Tutup aplikasi lain yang memakainya, lalu coba lagi.";
  }
  return "Kamera gagal dibuka. Periksa perangkat dan izin browser, lalu coba lagi.";
}

export default function CameraStation({ demoEnabled }: { demoEnabled: boolean }) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const request = useRef(0);
  const [state, setState] = useState<CameraState>("idle");
  const [error, setError] = useState("");
  const [connection, setConnection] = useState("Belum diperiksa");
  const reduced = useReducedMotion();
  const starting = state === "starting";
  const live = state === "live";
  const checking = connection === "Memeriksa koneksi…";

  const release = useCallback(() => {
    request.current++;
    stream.current?.getTracks().forEach(track => track.stop());
    stream.current = null;
    if (video.current) video.current.srcObject = null;
  }, []);

  const stop = useCallback((reason = "") => {
    release();
    setError(reason);
    setState(reason ? "error" : "idle");
  }, [release]);

  useEffect(() => {
    const onPageHide = () => stop();
    const onVisibility = () => {
      if (document.hidden) stop();
    };
    window.addEventListener("pagehide", onPageHide);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.removeEventListener("pagehide", onPageHide);
      document.removeEventListener("visibilitychange", onVisibility);
      release();
    };
  }, [release, stop]);

  async function start() {
    if (!navigator.mediaDevices?.getUserMedia) {
      stop("Buka halaman lewat localhost atau HTTPS di browser yang mendukung kamera.");
      return;
    }
    const id = ++request.current;
    setError("");
    setState("starting");
    try {
      const input = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user" },
        audio: false,
      });
      if (id !== request.current || !video.current) {
        input.getTracks().forEach(track => track.stop());
        return;
      }
      stream.current = input;
      const track = input.getVideoTracks()[0];
      const disconnected = "Kamera terputus. Sambungkan kembali, lalu coba lagi.";
      if (!track || track.readyState === "ended") {
        stop(disconnected);
        return;
      }
      track.onended = () => {
        if (id === request.current) stop(disconnected);
      };
      video.current.srcObject = input;
      await video.current.play();
      if (id === request.current) setState("live");
    } catch (cause) {
      if (id === request.current) stop(explainCameraError(cause));
    }
  }

  async function check() {
    setConnection("Memeriksa koneksi…");
    try {
      const res = await fetch("/api/ready", { signal: AbortSignal.timeout(5000), cache: "no-store" });
      if (res.status === 503) return setConnection("Database belum siap");
      if (!res.ok || (await res.json()).status !== "ok") throw Error();
      setConnection("API dan database terhubung");
    } catch {
      setConnection("API belum dapat dijangkau");
    }
  }

  return (
    <main className="station">
      <header className="station-header">
        <div className="station-brand"><ScanFace aria-hidden="true" size={27} /> Universitas Bumigora</div>
        <span>UAS Deep Learning · Kelompok 17</span>
      </header>
      <section className="station-content" aria-labelledby="title">
        <div className="viewfinder">
          <video ref={video} muted playsInline aria-label="Pratinjau kamera" className={live ? "live" : ""} />
          <div className="face-guide" aria-hidden="true" />
          {!live && <CameraOff className="camera-placeholder" aria-hidden="true" size={36} strokeWidth={1.4} />}
          <div className="camera-state" role="status">
            <span className={live ? "on" : ""} />
            {live ? "Kamera aktif" : starting ? "Menunggu izin" : "Kamera nonaktif"}
          </div>
        </div>
        <div className="station-controls">
          <h1 id="title">Absensi wajah</h1>
          <motion.div key={state} initial={reduced ? false : { opacity: 0.55 }} animate={{ opacity: 1 }}>
            <p className={error ? "camera-error" : ""} role={error ? "alert" : "status"}>
              {error || (starting ? "Pilih Izinkan saat browser meminta akses kamera." :
                live ? "Posisikan satu wajah di tengah bingkai dan pastikan pencahayaan cukup." :
                "Aktifkan kamera untuk melihat posisi wajah dan pencahayaan.")}
            </p>
          </motion.div>
          <button type="button" className="camera-action" onClick={live || starting ? () => stop() : start}>
            {live || starting ? <CameraOff aria-hidden="true" size={19} /> : <Camera aria-hidden="true" size={19} />}
            {live ? "Matikan kamera" : starting ? "Batalkan" : error ? "Coba lagi" : "Aktifkan kamera"}
          </button>
          <p className="camera-privacy"><ShieldCheck aria-hidden="true" size={19} /> Pratinjau berjalan di perangkat ini. Pencatatan kehadiran belum aktif.</p>
          {demoEnabled && <div className="demo-entry">
            <a href="/login">Buka simulasi absensi</a>
            <p>Registrasi, pemindaian, dan riwayat dengan data contoh. Kamera tidak diperlukan.</p>
          </div>}
        </div>
      </section>
      <footer className="station-footer">
        <button type="button" disabled={checking} onClick={check}><Wifi aria-hidden="true" size={18} /> Periksa koneksi</button>
        <span role="status">{connection}</span>
      </footer>
    </main>
  );
}