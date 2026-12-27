"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, Camera, CameraOff, CheckCircle2, Play, Pause, RefreshCw, Search, Trash2 } from "lucide-react";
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
  isEnrollFrameResult,
  isEnrollSession,
  isProfileList,
  sendFrameRequest,
  type EnrollSession,
  type ProfileItem,
} from "../../recognition-client";

export default function LiveEnroll() {
  const [rows, setRows] = useState<ProfileItem[]>([]);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [selected, setSelected] = useState<ProfileItem | null>(null);
  const [consent, setConsent] = useState(false);
  const [cameras, setCameras] = useState<CameraOption[]>([]);
  const [selectedDevice, setSelectedDevice] = useState("");
  const [probingCam, setProbingCam] = useState(false);
  const [cameraLive, setCameraLive] = useState(false);
  const [session, setSession] = useState<EnrollSession | null>(null);
  const [count, setCount] = useState(0);
  const [pose, setPose] = useState<string | null>(null);
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);
  const [autoMode, setAutoMode] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const sessionRef = useRef<EnrollSession | null>(null);
  const autoRef = useRef(false);
  const sendingRef = useRef(false);
  const abortRef = useRef<AbortController | null>(null);
  const timerRef = useRef<number | null>(null);
  const listAbort = useRef<AbortController | null>(null);
  const autoPicked = useRef(false);

  const loadProfiles = useCallback(async () => {
    listAbort.current?.abort();
    const ctrl = new AbortController();
    listAbort.current = ctrl;
    setLoading(true);
    setError("");
    try {
      const result = await accountRequest(
        "admin/face-profiles?" + new URLSearchParams({ q: filter, offset: String(offset) }),
        undefined,
        ctrl.signal,
      );
      if (ctrl.signal.aborted) return;
      if (!isProfileList(result)) throw new Error();
      setRows(result.items);
      setHasMore(result.has_more);
      if (!autoPicked.current) {
        const param = new URLSearchParams(window.location.search).get("student");
        const targetId = param ? Number(param) : NaN;
        if (Number.isSafeInteger(targetId)) {
          const found = result.items.find((item) => item.student_id === targetId);
          if (found) {
            autoPicked.current = true;
            setSelected(found);
          }
        }
      }
    } catch (cause) {
      if (ctrl.signal.aborted) return;
      if (cause instanceof AccountError && cause.status === 401) {
        window.location.replace("/masuk");
        return;
      }
      if (cause instanceof AccountError && cause.status === 403) {
        window.location.replace("/mahasiswa");
        return;
      }
      setError(errorMessage(cause));
    } finally {
      if (!ctrl.signal.aborted) setLoading(false);
    }
  }, [filter, offset]);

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
    void loadProfiles();
    void syncDevices();
    const onChange = () => void syncDevices();
    navigator.mediaDevices?.addEventListener?.("devicechange", onChange);
    return () => {
      listAbort.current?.abort();
      navigator.mediaDevices?.removeEventListener?.("devicechange", onChange);
    };
  }, [loadProfiles, syncDevices]);

  const stopCamera = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    autoRef.current = false;
    setAutoMode(false);
    abortRef.current?.abort();
    abortRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraLive(false);
  }, []);

  const cancelSession = useCallback(
    async (keepalive = false) => {
      stopCamera();
      const active = sessionRef.current;
      sessionRef.current = null;
      setSession(null);
      setCount(0);
      setPose(null);
      setFeedback("");
      if (active) {
        try {
          await deleteAccountResource("admin/face-enroll/sessions/" + active.session_id, keepalive);
        } catch {
          // Sesi akan kedaluwarsa otomatis di server.
        }
      }
    },
    [stopCamera],
  );

  useEffect(() => {
    const onHide = () => {
      void cancelSession(true);
    };
    const onVisibility = () => {
      if (document.hidden && (streamRef.current || sessionRef.current)) {
        void cancelSession(true);
      }
    };
    window.addEventListener("pagehide", onHide);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.removeEventListener("pagehide", onHide);
      document.removeEventListener("visibilitychange", onVisibility);
      void cancelSession(true);
    };
  }, [cancelSession]);

  async function detectCameras() {
    if (probingCam || busy || session) return;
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

  async function startEnrollment() {
    if (!selected || !consent || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    setFeedback("Membuka kamera dan memulai sesi registrasi...");
    try {
      const stream = await openCameraStream(selectedDevice);
      streamRef.current = stream;
      const activeId = stream.getVideoTracks()[0]?.getSettings().deviceId;
      void syncDevices(activeId);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraLive(true);

      const started = await accountRequest("admin/face-enroll/sessions", {
        student_id: selected.student_id,
        consent_accepted: true,
      });
      if (!isEnrollSession(started)) throw new Error("Respons sesi tidak valid.");
      sessionRef.current = started;
      setSession(started);
      setCount(started.count);
      setPose(started.pose);
      setFeedback("Kamera aktif. Ambil sampel secara manual atau aktifkan mode otomatis.");
    } catch (cause) {
      stopCamera();
      if (cause instanceof AccountError) {
        if (cause.status === 401) {
          window.location.replace("/masuk");
          return;
        }
        setError(cause.message);
      } else {
        setError(explainCameraError(cause));
      }
      setFeedback("");
    } finally {
      setBusy(false);
    }
  }

  const sendOneFrame = useCallback(async (verify = false) => {
    const active = sessionRef.current;
    const video = videoRef.current;
    if (!active || !video || sendingRef.current) return;
    sendingRef.current = true;
    setBusy(true);
    setError("");
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      const blob = await captureFrameBlob(video);
      const result = await sendFrameRequest(
        `admin/face-enroll/sessions/${active.session_id}/${verify ? "verify" : "frame"}`,
        blob,
        ctrl.signal,
      );
      if (ctrl.signal.aborted) return;
      if (!isEnrollFrameResult(result)) throw new Error("Respons server tidak sesuai.");
      setCount(result.count);
      setPose(result.pose);
      setFeedback(result.message);
      if (result.completed) {
        sessionRef.current = null;
        setSession(null);
        stopCamera();
        setNotice(`Profil wajah ${active.name} (${active.nim}) berhasil disimpan (${result.count} sampel).`);
        setSelected(null);
        setConsent(false);
        await loadProfiles();
        return;
      }
      if (result.count >= result.target) {
        autoRef.current = false;
        setAutoMode(false);
      } else if (autoRef.current && sessionRef.current) {
        timerRef.current = window.setTimeout(() => {
          void sendOneFrame();
        }, 350);
      }
    } catch (cause) {
      if (ctrl.signal.aborted) return;
      autoRef.current = false;
      setAutoMode(false);
      if (cause instanceof AccountError && cause.status === 401) {
        window.location.replace("/masuk");
        return;
      }
      if (cause instanceof AccountError && cause.status === 404) {
        await cancelSession(false);
      }
      setError(errorMessage(cause));
    } finally {
      sendingRef.current = false;
      if (!ctrl.signal.aborted) setBusy(false);
    }
  }, [cancelSession, loadProfiles, stopCamera]);

  function toggleAuto() {
    if (autoRef.current) {
      autoRef.current = false;
      setAutoMode(false);
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    } else {
      autoRef.current = true;
      setAutoMode(true);
      void sendOneFrame();
    }
  }

  async function removeProfile(item: ProfileItem) {
    if (!window.confirm(`Hapus profil wajah ${item.name} (${item.nim})? Riwayat absensi tidak dihapus.`)) return;
    setError("");
    setNotice("");
    try {
      await deleteAccountResource("admin/face-profiles/" + item.student_id);
      setNotice(`Profil wajah ${item.name} dihapus.`);
      await loadProfiles();
    } catch (cause) {
      setError(errorMessage(cause));
    }
  }

  return (
    <section className="account-dashboard">
      <div className="account-dashboard-head">
        <div>
          <h1>Registrasi wajah kamera</h1>
          <p>Daftarkan referensi wajah MobileNetV2 langsung dari kamera laptop atau HP. Foto mentah tidak disimpan.</p>
        </div>
        <Link className="account-primary" href="/admin/absensi">
          Buka absensi live <ArrowRight size={16} aria-hidden="true" />
        </Link>
      </div>

      {error && (
        <div role="alert" className="account-error">
          {error}
        </div>
      )}
      {notice && (
        <div role="status" className="account-notice live-banner-ok">
          <CheckCircle2 size={20} aria-hidden="true" /> <span>{notice}</span>
          <Link href="/admin/absensi" className="account-primary" style={{ marginLeft: "auto" }}>
            Uji di absensi live <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
      )}

      {selected && (
        <div className="enrollment-grid live-panel">
          <div className="enrollment-visual">
            <div className="viewfinder enrollment-guide">
              <video
                ref={videoRef}
                muted
                playsInline
                aria-label="Pratinjau kamera registrasi"
                className={(cameraLive ? "live " : "") + (cameras.find((c) => c.deviceId === selectedDevice)?.isRear ? "rear" : "")}
              />
              <div className="face-guide" aria-hidden="true" />
              {!cameraLive && <CameraOff className="camera-placeholder" aria-hidden="true" size={36} strokeWidth={1.4} />}
              <div className="camera-state" role="status">
                <span className={cameraLive ? "on" : ""} />
                {cameraLive ? "Kamera aktif" : "Kamera nonaktif"}
              </div>
            </div>
            {session && (
              <div className="enrollment-progress">
                <div>
                  <strong>{pose ?? "Verifikasi wajah"}</strong>
                  <span>
                    {count} / {session.target} sampel
                  </span>
                </div>
                <progress value={count} max={session.target} aria-label="Progres sampel wajah" />
              </div>
            )}
          </div>

          <div className="enrollment-controls">
            <h2>{selected.name}</h2>
            <p>
              NIM {selected.nim}
              {selected.has_profile ? " · Profil lama akan diganti setelah selesai." : " · Belum memiliki profil wajah."}
            </p>

            {!session ? (
              <>
                <div className="camera-picker-block">
                  <label className="enrollment-select" htmlFor="enroll-camera-select">
                    Pilihan kamera
                  </label>
                  <div className="camera-picker-row">
                    <select
                      id="enroll-camera-select"
                      value={selectedDevice}
                      disabled={busy || probingCam}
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
                      disabled={busy || probingCam}
                      onClick={() => void detectCameras()}
                    >
                      <RefreshCw size={15} aria-hidden="true" />
                      {probingCam ? "Mendeteksi…" : "Deteksi kamera"}
                    </button>
                  </div>
                </div>
                <label className="enrollment-check">
                  <input
                    type="checkbox"
                    checked={consent}
                    disabled={busy}
                    onChange={(e) => setConsent(e.target.checked)}
                  />
                  Mahasiswa menyetujui pengambilan sampel wajah untuk demo absensi MobileNetV2 (hanya vektor fitur yang disimpan).
                </label>
                <div className="student-actions">
                  <button
                    type="button"
                    className="account-primary"
                    disabled={!consent || busy}
                    onClick={() => void startEnrollment()}
                  >
                    <Camera size={18} aria-hidden="true" /> {busy ? "Memulai..." : "Aktifkan kamera & mulai"}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      setSelected(null);
                      setConsent(false);
                    }}
                  >
                    Batal
                  </button>
                </div>
              </>
            ) : (
              <>
                <p role="status" className="live-feedback">
                  {feedback || "Posisikan satu wajah di tengah bingkai, lalu ambil sampel."}
                </p>
                <div className="student-actions">
                  <button
                    type="button"
                    className="account-primary"
                    disabled={busy || autoMode}
                    onClick={() => void sendOneFrame(count >= session.target)}
                  >
                    <Camera size={18} aria-hidden="true" /> {busy ? "Memproses..." : count >= session.target ? "Verifikasi wajah" : "Ambil 1 sampel"}
                  </button>
                  {count < session.target && <button type="button" onClick={toggleAuto}>
                    {autoMode ? <Pause size={18} aria-hidden="true" /> : <Play size={18} aria-hidden="true" />}
                    {autoMode ? "Jeda otomatis" : "Ambil otomatis"}
                  </button>}
                  <button type="button" onClick={() => void cancelSession(false)}>
                    <CameraOff size={18} aria-hidden="true" /> Batalkan sesi
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      <form
        className="student-search"
        onSubmit={(e) => {
          e.preventDefault();
          setOffset(0);
          if (filter === query.trim() && offset === 0) void loadProfiles();
          else setFilter(query.trim());
        }}
      >
        <label>
          Cari mahasiswa
          <input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={120} placeholder="Nama atau NIM" />
        </label>
        <button disabled={loading}>
          <Search size={17} aria-hidden="true" /> Cari
        </button>
        <button type="button" disabled={loading} onClick={() => void loadProfiles()}>
          <RefreshCw size={16} aria-hidden="true" /> Perbarui
        </button>
      </form>

      {loading ? (
        <p role="status">Memuat daftar mahasiswa...</p>
      ) : rows.length === 0 ? (
        <div className="account-notice">
          <h2>Belum ada data mahasiswa</h2>
          <p>Tambahkan mahasiswa terlebih dahulu di menu Kelola mahasiswa.</p>
          <a className="account-primary" href="/admin/mahasiswa" style={{ marginTop: ".75rem" }}>
            Kelola mahasiswa
          </a>
        </div>
      ) : (
        <div className="student-table-wrap">
          <table className="student-table">
            <thead>
              <tr>
                <th scope="col">Mahasiswa</th>
                <th scope="col">Status profil wajah</th>
                <th scope="col">Tindakan</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item) => (
                <tr key={item.student_id}>
                  <td>
                    <strong>{item.name}</strong>
                    <span>{item.nim}</span>
                  </td>
                  <td>
                    {item.has_profile ? (
                      <span className={item.compatible ? "history-present" : "account-error"}>
                        {item.compatible
                          ? `Terdaftar (${item.sample_count} sampel)`
                          : "Versi pipeline berbeda — perlu daftar ulang"}
                      </span>
                    ) : (
                      "Belum terdaftar"
                    )}
                  </td>
                  <td>
                    <div className="student-actions">
                      <button
                        type="button"
                        className="account-primary"
                        disabled={!!session}
                        onClick={() => {
                          setSelected(item);
                          setConsent(false);
                          setError("");
                          setNotice("");
                        }}
                      >
                        <Camera size={16} aria-hidden="true" /> {item.has_profile ? "Daftar ulang" : "Daftarkan wajah"}
                      </button>
                      {item.has_profile && (
                        <button type="button" disabled={!!session} onClick={() => void removeProfile(item)}>
                          <Trash2 size={16} aria-hidden="true" /> Hapus profil
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="student-actions">
        <button disabled={loading || offset === 0} onClick={() => setOffset(Math.max(0, offset - 25))}>
          Sebelumnya
        </button>
        <button disabled={loading || !hasMore} onClick={() => setOffset(offset + 25)}>
          Berikutnya
        </button>
      </div>
    </section>
  );
}
