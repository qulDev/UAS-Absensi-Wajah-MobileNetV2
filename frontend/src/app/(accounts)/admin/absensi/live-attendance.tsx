"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, CameraOff, CheckCircle2, RefreshCw, ShieldAlert, UserCheck, Users } from "lucide-react";
import { accountRequest, AccountError, errorMessage } from "../../client";
import {
  listVideoCameras,
  openCameraStream,
  requestCameraList,
  type CameraOption,
} from "../../camera-devices";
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
} from "../../recognition-client";

type SessionLogEntry = {
  id: string;
  status: "hadir" | "sudah_absen";
  name: string;
  nim: string;
  recorded_at: string;
  score: number | null;
};

export default function LiveAttendance() {
  const [cameras, setCameras] = useState<CameraOption[]>([]);
  const [selectedDevice, setSelectedDevice] = useState("");
  const [probingCam, setProbingCam] = useState(false);
  const [running, setRunning] = useState(false);
  const [starting, setStarting] = useState(false);
  const [statusInfo, setStatusInfo] = useState<RecognitionStatus | null>(null);
  const [session, setSession] = useState<ScanSession | null>(null);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [sessionLog, setSessionLog] = useState<SessionLogEntry[]>([]);
  const [error, setError] = useState("");
  const [lastLatency, setLastLatency] = useState<number | null>(null);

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
    accountRequest("admin/recognition/status", undefined, ctrl.signal)
      .then((raw) => {
        if (!ctrl.signal.aborted && isRecognitionStatus(raw)) setStatusInfo(raw);
      })
      .catch((cause) => {
        if (ctrl.signal.aborted) return;
        if (cause instanceof AccountError && cause.status === 401) window.location.replace("/masuk");
        else if (cause instanceof AccountError && cause.status === 403) window.location.replace("/mahasiswa");
      });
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
        await deleteAccountResource("admin/attendance/sessions/" + active.session_id, keepalive);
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
        `admin/attendance/sessions/${active.session_id}/scan`,
        blob,
        ctrl.signal,
      );
      if (ctrl.signal.aborted || !runningRef.current) return;
      if (!isScanResult(raw)) throw new Error("Respons pemindaian tidak valid.");
      setLastLatency(Math.round(performance.now() - startedAt));
      setResult(raw);
      setError("");
      if ((raw.status === "hadir" || raw.status === "sudah_absen") && raw.name && raw.nim && raw.recorded_at) {
        const entry: SessionLogEntry = {
          id: `${raw.nim}-${Date.now()}`,
          status: raw.status,
          name: raw.name,
          nim: raw.nim,
          recorded_at: raw.recorded_at,
          score: raw.score,
        };
        setSessionLog((prev) => [entry, ...prev].slice(0, 12));
      }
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
      if (cause instanceof AccountError && cause.status === 401) {
        await stopScan(false);
        window.location.replace("/masuk");
        return;
      }
      if (cause instanceof AccountError && cause.status === 404) {
        await stopScan(false);
        setError("Sesi pemindaian berakhir. Tekan Mulai pemindaian untuk membuka sesi baru.");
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
      const started = await accountRequest("admin/attendance/sessions", {});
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
        if (cause.status === 401) {
          window.location.replace("/masuk");
          return;
        }
        setError(cause.message);
      } else {
        setError(explainCameraError(cause));
      }
    }
  }

  const activeCamera = cameras.find((c) => c.deviceId === selectedDevice);
  const required = result?.required ?? session?.stable_frames ?? statusInfo?.stable_frames ?? 3;
  const streak = result?.streak ?? 0;
  const profileCount = session?.profile_count ?? statusInfo?.enrolled_count ?? null;
  const threshold = session?.threshold ?? statusInfo?.threshold ?? null;
  const detector = session?.detector ?? statusInfo?.detector ?? null;
  const modelReady = session?.ready ?? statusInfo?.ready ?? false;
  const completed = result !== null && nextScanDelay(result.status) === null;

  const tone =
    result?.status === "hadir"
      ? "live-result-ok"
      : result?.status === "sudah_absen"
        ? "live-result-dup"
        : result?.status === "tidak_dikenali"
          ? "live-result-reject"
          : "live-result-neutral";

  return (
    <section className="account-dashboard">
      <div className="account-dashboard-head">
        <div>
          <h1>Pemindaian absensi live</h1>
          <p>Pengenalan wajah MobileNetV2 (3 bobot FINAL). Hanya 1 frame aktif diproses pada satu waktu.</p>
        </div>
        {detector && threshold !== null && (
          <span className={modelReady ? "status-badge ok" : "status-badge muted"}>
            <CheckCircle2 size={14} aria-hidden="true" />
            {modelReady ? "Model siap" : "Model siaga"} · {detector.toUpperCase()} · ambang {threshold.toFixed(2)} ·{" "}
            {profileCount ?? 0} profil
          </span>
        )}
      </div>

      {profileCount === 0 && (
        <div className="account-notice live-banner-ok">
          <span>Belum ada profil wajah terdaftar. Daftarkan minimal satu mahasiswa terlebih dahulu.</span>
          <Link href="/admin/registrasi-kamera" className="account-primary" style={{ marginLeft: "auto" }}>
            Registrasi wajah sekarang
          </Link>
        </div>
      )}

      <div className="enrollment-grid">
        <div className="enrollment-visual">
          <div className="viewfinder enrollment-guide">
            <video
              ref={videoRef}
              muted
              playsInline
              aria-label="Kamera absensi live"
              className={(running ? "live " : "") + (activeCamera?.isRear ? "rear" : "")}
            />
            <div className="face-guide" aria-hidden="true" />
            {!running && <CameraOff className="camera-placeholder" aria-hidden="true" size={38} strokeWidth={1.4} />}
            <div className="camera-state" role="status">
              <span className={running ? "on" : ""} />
              {running ? "Memindai live" : starting ? "Menyiapkan kamera…" : completed ? "Pemindaian selesai" : "Kamera nonaktif"}
            </div>
          </div>

          {running && (
            <div className="live-streak" role="status" aria-label={`Kestabilan ${streak} dari ${required}`}>
              <span>Kestabilan frame berurutan</span>
              <div className="live-dots">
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

        <div className="enrollment-controls">
          <div className="camera-picker-block">
            <label className="enrollment-select" htmlFor="admin-camera-select">
              Pilihan kamera
            </label>
            <div className="camera-picker-row">
              <select
                id="admin-camera-select"
                value={selectedDevice}
                disabled={running || starting || probingCam}
                onChange={(e) => setSelectedDevice(e.target.value)}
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
                disabled={running || starting || probingCam}
                onClick={() => void detectCameras()}
              >
                <RefreshCw size={15} aria-hidden="true" />
                {probingCam ? "Mendeteksi…" : "Deteksi kamera"}
              </button>
            </div>
          </div>

          <button
            type="button"
            className="account-primary"
            disabled={starting}
            onClick={() => (running ? void stopScan(false) : void startScan())}
          >
            {running ? <CameraOff size={19} aria-hidden="true" /> : <Camera size={19} aria-hidden="true" />}
            {running ? "Hentikan pemindaian" : starting ? "Menghubungkan…" : completed ? "Mulai absen berikutnya" : "Mulai pemindaian live"}
          </button>

          {error && (
            <div role="alert" className="account-error">
              {error}
            </div>
          )}

          {result && (
            <div role="status" className={`live-result ${tone}`}>
              <div className="live-result-head">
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
                <div className="live-identity">
                  <strong>{result.name}</strong>
                  <span>
                    NIM {result.nim} · {formatWitaClock(result.recorded_at)}
                  </span>
                </div>
              )}
              <div className="live-meta">
                {result.score !== null && <span>Cosine: {result.score.toFixed(4)}</span>}
                {lastLatency !== null && <span>Latensi: {lastLatency} ms</span>}
              </div>
            </div>
          )}

          <div className="session-feed">
            <div className="recent-head">
              <h2>Tercatat pada sesi ini</h2>
              <Link href="/admin/riwayat" className="account-back" style={{ marginBottom: 0 }}>
                Lihat semua riwayat
              </Link>
            </div>
            {sessionLog.length === 0 ? (
              <p className="account-note">Belum ada hasil kehadiran pada sesi ini.</p>
            ) : (
              <ul className="session-feed-list">
                {sessionLog.map((item) => (
                  <li key={item.id}>
                    <div>
                      <strong>{item.name}</strong>
                      <span>
                        {item.nim} · {formatWitaClock(item.recorded_at)}
                        {item.score !== null ? ` · Cosine ${item.score.toFixed(4)}` : ""}
                      </span>
                    </div>
                    <span className={item.status === "hadir" ? "status-badge ok" : "status-badge muted"}>
                      {item.status === "hadir" ? "Hadir" : "Sudah absen"}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
