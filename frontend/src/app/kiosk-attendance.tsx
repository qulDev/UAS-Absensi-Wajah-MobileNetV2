"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Camera,
  CameraOff,
  CheckCircle2,
  KeyRound,
  RefreshCw,
  ScanFace,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  Users,
  Wifi,
} from "lucide-react";
import { accountRequest, AccountError, errorMessage } from "./(accounts)/client";
import {
  listVideoCameras,
  openCameraStream,
  requestCameraList,
  type CameraOption,
} from "./(accounts)/camera-devices";
import {
  captureFrameBlob,
  deleteAccountResource,
  explainCameraError,
  formatWitaClock,
  isRecognitionStatus,
  isScanResult,
  isScanSession,
  nextScanDelay,
  scanStatusLabels,
  sendFrameRequest,
  type RecognitionStatus,
  type ScanResult,
  type ScanSession,
} from "./(accounts)/recognition-client";

export default function KioskAttendance({ demoEnabled }: { demoEnabled: boolean }) {
  const [cameras, setCameras] = useState<CameraOption[]>([]);
  const [selectedDevice, setSelectedDevice] = useState("");
  const [probingCam, setProbingCam] = useState(false);
  const [running, setRunning] = useState(false);
  const [starting, setStarting] = useState(false);
  const [statusInfo, setStatusInfo] = useState<RecognitionStatus | null>(null);
  const [session, setSession] = useState<ScanSession | null>(null);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState("");
  const [lastLatency, setLastLatency] = useState<number | null>(null);
  const [connection, setConnection] = useState("Belum diperiksa");

  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const sessionRef = useRef<ScanSession | null>(null);
  const runningRef = useRef(false);
  const abortRef = useRef<AbortController | null>(null);
  const timerRef = useRef<number | null>(null);

  const syncDevices = useCallback(async (preferredId?: string) => {
    const list = await listVideoCameras();
    setCameras(list);
    if (preferredId && list.some((c) => c.deviceId === preferredId)) {
      setSelectedDevice(preferredId);
    } else if (list.length > 0) {
      setSelectedDevice((prev) => (prev && list.some((c) => c.deviceId === prev) ? prev : list[0].deviceId));
    }
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    accountRequest("public/attendance/status", undefined, ctrl.signal)
      .then((raw) => {
        if (!ctrl.signal.aborted && isRecognitionStatus(raw)) setStatusInfo(raw);
      })
      .catch(() => {});
    void syncDevices();
    const onChange = () => void syncDevices();
    navigator.mediaDevices?.addEventListener?.("devicechange", onChange);
    return () => {
      ctrl.abort();
      navigator.mediaDevices?.removeEventListener?.("devicechange", onChange);
    };
  }, [syncDevices]);

  const stopScan = useCallback(async (keepalive = false) => {
    runningRef.current = false;
    setRunning(false);
    setStarting(false);
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    abortRef.current?.abort();
    abortRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    const active = sessionRef.current;
    sessionRef.current = null;
    setSession(null);
    if (active) {
      try {
        await deleteAccountResource("public/attendance/sessions/" + active.session_id, keepalive);
      } catch {
        // Sesi berakhir otomatis di server.
      }
    }
  }, []);

  useEffect(() => {
    const onHide = () => {
      void stopScan(true);
    };
    const onVisibility = () => {
      if (document.hidden && (runningRef.current || sessionRef.current)) {
        void stopScan(true);
      }
    };
    window.addEventListener("pagehide", onHide);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.removeEventListener("pagehide", onHide);
      document.removeEventListener("visibilitychange", onVisibility);
      void stopScan(true);
    };
  }, [stopScan]);

  async function detectCameras() {
    if (probingCam || running || starting) return;
    setProbingCam(true);
    setError("");
    try {
      const list = await requestCameraList();
      setCameras(list);
      if (list.length === 0) {
        setError("Kamera tidak ditemukan pada perangkat ini.");
      } else if (!selectedDevice || !list.some((c) => c.deviceId === selectedDevice)) {
        setSelectedDevice(list[0].deviceId);
      }
    } catch (cause) {
      setError(explainCameraError(cause));
    } finally {
      setProbingCam(false);
    }
  }

  const scanLoop = useCallback(async () => {
    const active = sessionRef.current;
    const video = videoRef.current;
    if (!runningRef.current || !active || !video) return;
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const startedAt = performance.now();
    try {
      const blob = await captureFrameBlob(video);
      const raw = await sendFrameRequest(
        `public/attendance/sessions/${active.session_id}/scan`,
        blob,
        ctrl.signal,
      );
      if (ctrl.signal.aborted || !runningRef.current) return;
      if (!isScanResult(raw)) throw new Error("Respons pemindaian tidak valid.");
      setLastLatency(Math.round(performance.now() - startedAt));
      setResult(raw);
      setError("");
      // Jeda adaptif: cepat saat sedang menstabilkan 3 frame, lebih hemat request saat kosong/asing.
      const delay = nextScanDelay(raw.status);
      if (delay === null) {
        await stopScan(false);
        return;
      }
      timerRef.current = window.setTimeout(() => {
        void scanLoop();
      }, delay);
    } catch (cause) {
      if (ctrl.signal.aborted || !runningRef.current) return;
      if (cause instanceof AccountError && cause.status === 404) {
        await stopScan(false);
        setError("Sesi pemindaian berakhir. Tekan Mulai absen wajah untuk memulai lagi.");
        return;
      }
      setError(errorMessage(cause));
      const backoff = cause instanceof AccountError && cause.status === 429 ? 4000 : 1800;
      timerRef.current = window.setTimeout(() => {
        void scanLoop();
      }, backoff);
    }
  }, [stopScan]);

  async function startScan() {
    if (runningRef.current || starting) return;
    setStarting(true);
    setError("");
    setResult(null);
    setLastLatency(null);
    try {
      const stream = await openCameraStream(selectedDevice);
      streamRef.current = stream;
      const activeId = stream.getVideoTracks()[0]?.getSettings().deviceId;
      void syncDevices(activeId);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      const started = await accountRequest("public/attendance/sessions", {});
      if (!isScanSession(started)) throw new Error("Respons sesi pemindaian tidak valid.");
      sessionRef.current = started;
      setSession(started);
      runningRef.current = true;
      setRunning(true);
      setStarting(false);
      timerRef.current = window.setTimeout(() => {
        void scanLoop();
      }, 350);
    } catch (cause) {
      await stopScan(false);
      if (cause instanceof AccountError) {
        setError(cause.message);
      } else {
        setError(explainCameraError(cause));
      }
    }
  }

  async function checkConnection() {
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

  const activeCamera = cameras.find((c) => c.deviceId === selectedDevice);
  const required = result?.required ?? session?.stable_frames ?? statusInfo?.stable_frames ?? 3;
  const streak = result?.streak ?? 0;
  const profileCount = session?.profile_count ?? statusInfo?.enrolled_count ?? null;
  const threshold = session?.threshold ?? statusInfo?.threshold ?? null;
  const detector = session?.detector ?? statusInfo?.detector ?? null;
  const modelReady = session?.ready ?? statusInfo?.ready ?? false;
  const checking = connection === "Memeriksa koneksi…";
  const completed = result !== null && nextScanDelay(result.status) === null;

  const tone =
    result?.status === "hadir"
      ? "kiosk-result-ok"
      : result?.status === "sudah_absen"
        ? "kiosk-result-dup"
        : result?.status === "tidak_dikenali"
          ? "kiosk-result-reject"
          : "kiosk-result-neutral";

  return (
    <main className="station">
      <header className="station-header">
        <div className="station-brand">
          <ScanFace aria-hidden="true" size={27} />
          <span>Universitas Bumigora</span>
          <span className="kiosk-tag">UAS Deep Learning · Kelompok 2</span>
        </div>
        <Link href="/masuk" className="kiosk-admin-link">
          <KeyRound size={16} aria-hidden="true" />
          <span>Login Admin</span>
        </Link>
      </header>

      <section className="station-content kiosk-layout" aria-labelledby="title">
        <div className="kiosk-visual">
          <div className="viewfinder">
            <video
              ref={videoRef}
              muted
              playsInline
              aria-label="Kamera absensi wajah"
              className={(running ? "live " : "") + (activeCamera?.isRear ? "rear" : "")}
            />
            <div className="face-guide" aria-hidden="true" />
            {!running && <CameraOff className="camera-placeholder" aria-hidden="true" size={38} strokeWidth={1.4} />}
            <div className="camera-state" role="status">
              <span className={running ? "on" : ""} />
              {running ? "Memindai wajah…" : starting ? "Membuka kamera…" : completed ? "Pemindaian selesai" : "Kamera nonaktif"}
            </div>
          </div>

          {running && (
            <div className="kiosk-streak" role="status" aria-label={`Kestabilan ${streak} dari ${required}`}>
              <span>Kestabilan frame berurutan</span>
              <div className="kiosk-dots">
                {Array.from({ length: required }, (_, idx) => (
                  <span key={idx} className={idx < streak ? "filled" : ""} />
                ))}
              </div>
              <strong>
                {streak}/{required}
              </strong>
            </div>
          )}
        </div>

        <div className="station-controls kiosk-controls">
          <h1 id="title">Absensi wajah</h1>
          <p>Posisikan satu wajah di tengah bingkai, lalu tekan Mulai absen wajah.</p>

          {detector && threshold !== null && (
            <div className={modelReady ? "kiosk-pill ok" : "kiosk-pill"}>
              <CheckCircle2 size={14} aria-hidden="true" />
              <span>
                MobileNetV2 · {detector.toUpperCase()} · {profileCount ?? 0} profil terdaftar
              </span>
            </div>
          )}

          <div className="camera-picker-block">
            <label className="camera-select" htmlFor="kiosk-camera-select">
              Pilihan kamera
            </label>
            <div className="camera-picker-row">
              <select
                id="kiosk-camera-select"
                value={selectedDevice}
                disabled={running || starting || probingCam}
                onChange={(event) => setSelectedDevice(event.target.value)}
              >
                {cameras.length === 0 ? (
                  <option value="">Kamera bawaan perangkat</option>
                ) : (
                  cameras.map((cam) => (
                    <option key={cam.deviceId} value={cam.deviceId}>
                      {cam.label}
                    </option>
                  ))
                )}
              </select>
              <button
                type="button"
                className="camera-detect-btn"
                disabled={running || starting || probingCam}
                onClick={() => void detectCameras()}
                title="Minta izin kamera untuk menampilkan daftar kamera yang terpasang"
              >
                <RefreshCw size={15} aria-hidden="true" />
                {probingCam ? "Mendeteksi…" : "Deteksi kamera"}
              </button>
            </div>
          </div>

          <button
            type="button"
            className="camera-action kiosk-main-btn"
            disabled={starting}
            onClick={() => (running ? void stopScan(false) : void startScan())}
          >
            {running ? <CameraOff aria-hidden="true" size={20} /> : <Camera aria-hidden="true" size={20} />}
            {running ? "Hentikan kamera" : starting ? "Menyiapkan…" : completed ? "Mulai absen berikutnya" : "Mulai absen wajah"}
          </button>

          {error && (
            <div role="alert" className="kiosk-error">
              {error}
            </div>
          )}

          {result && (
            <div role="status" className={`kiosk-result ${tone}`}>
              <div className="kiosk-result-head">
                {result.status === "hadir" ? (
                  <CheckCircle2 size={24} aria-hidden="true" />
                ) : result.status === "sudah_absen" ? (
                  <UserCheck size={24} aria-hidden="true" />
                ) : result.status === "tidak_dikenali" ? (
                  <ShieldAlert size={24} aria-hidden="true" />
                ) : (
                  <Users size={24} aria-hidden="true" />
                )}
                <strong>{scanStatusLabels[result.status]}</strong>
              </div>
              <p>{result.message}</p>
              {(result.status === "hadir" || result.status === "sudah_absen") && result.name && result.recorded_at && (
                <div className="kiosk-identity">
                  <strong>{result.name}</strong>
                  <span>
                    NIM {result.nim} · {formatWitaClock(result.recorded_at)}
                  </span>
                </div>
              )}
              <div className="kiosk-meta">
                {result.score !== null && <span>Cosine: {result.score.toFixed(4)}</span>}
                {lastLatency !== null && <span>Latensi: {lastLatency} ms</span>}
              </div>
            </div>
          )}

          {profileCount === 0 && (
            <p className="kiosk-note">
              Belum ada wajah terdaftar. Admin dapat mendaftarkan mahasiswa melalui tombol <strong>Login Admin</strong> di atas.
            </p>
          )}

          <p className="camera-privacy">
            <ShieldCheck aria-hidden="true" size={19} /> Foto tidak disimpan. Kehadiran dicatat satu kali per hari WITA.
          </p>
        </div>
      </section>

      <footer className="station-footer">
        <button type="button" disabled={checking} onClick={checkConnection}>
          <Wifi aria-hidden="true" size={18} /> Periksa koneksi
        </button>
        <span role="status">{connection}</span>
        {demoEnabled && (
          <a href="/login" className="kiosk-sim-link">
            Simulasi lokal
          </a>
        )}
      </footer>
    </main>
  );
}
