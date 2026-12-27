"use client";
import Link from "next/link";
import { useEffect, useState, useRef, useCallback } from "react";
import {
  ArrowRight,
  CalendarCheck2,
  CalendarDays,
  Camera,
  CheckCircle2,
  RefreshCw,
  UserCheck,
  UserRound,
  Users,
} from "lucide-react";
import {
  accountRequest,
  AccountError,
  errorMessage,
  homeFor,
  isAccountHistory,
  isDashboard,
  type AdminHistoryEntry,
  type DashboardData,
  type Role,
} from "./client";
import { isRecognitionStatus, type RecognitionStatus } from "./recognition-client";

const timeShort = new Intl.DateTimeFormat("id-ID", {
  timeZone: "Asia/Makassar",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

export default function Dashboard({
  role,
  mobileDemo = false,
  recognition = false,
}: {
  role: Role;
  mobileDemo?: boolean;
  recognition?: boolean;
}) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [recStatus, setRecStatus] = useState<RecognitionStatus | null>(null);
  const [recent, setRecent] = useState<AdminHistoryEntry[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const request = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setError("");
    setLoading(true);
    try {
      const result = await accountRequest("dashboard", undefined, controller.signal);
      if (controller.signal.aborted) return;
      if (!isDashboard(result)) throw new Error();
      if (result.account.role !== role) {
        window.location.replace(homeFor(result.account.role));
        return;
      }
      setData(result);

      if (role === "admin") {
        const extras: Promise<void>[] = [];
        if (recognition) {
          extras.push(
            accountRequest("admin/recognition/status", undefined, controller.signal)
              .then((raw) => {
                if (!controller.signal.aborted && isRecognitionStatus(raw)) setRecStatus(raw);
              })
              .catch(() => {}),
          );
        }
        extras.push(
          accountRequest(
            "admin/attendance?" + new URLSearchParams({ date: result.date, offset: "0" }),
            undefined,
            controller.signal,
          )
            .then((raw) => {
              if (!controller.signal.aborted && isAccountHistory(raw, "admin", result.date)) {
                setRecent((raw.items as AdminHistoryEntry[]).slice(0, 5));
              }
            })
            .catch(() => {}),
        );
        await Promise.all(extras);
      }
    } catch (cause) {
      if (controller.signal.aborted) return;
      if (cause instanceof AccountError && cause.status === 401) {
        window.location.replace("/masuk");
        return;
      }
      setError(errorMessage(cause));
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }, [role, recognition]);

  useEffect(() => {
    void load();
    const visible = () => {
      if (!document.hidden) void load();
    };
    document.addEventListener("visibilitychange", visible);
    const interval = window.setInterval(visible, 60_000);
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) void load();
    };
    window.addEventListener("pageshow", restore);
    return () => {
      request.current?.abort();
      document.removeEventListener("visibilitychange", visible);
      window.clearInterval(interval);
      window.removeEventListener("pageshow", restore);
    };
  }, [load]);

  return (
    <section className="account-dashboard">
      <div className="account-dashboard-head">
        <div>
          <h1>Dashboard {role === "admin" ? "admin" : "mahasiswa"}</h1>
          {data && <p>Masuk sebagai {data.account.name ?? data.account.username}</p>}
        </div>
        <button type="button" disabled={loading} onClick={() => void load()}>
          <RefreshCw size={16} aria-hidden="true" /> Perbarui
        </button>
      </div>

      {loading && !data && <p role="status">Memuat akun dan ringkasan…</p>}
      {error && (
        <div role="alert" className="account-error">
          {error} <button onClick={() => void load()}>Coba lagi</button>
        </div>
      )}

      {data && (
        <>
          <div className="account-date">
            <CalendarDays size={18} aria-hidden="true" />
            <span>
              {new Intl.DateTimeFormat("id-ID", { dateStyle: "full", timeZone: "UTC" }).format(
                new Date(data.date + "T00:00:00Z"),
              )}{" "}
              · WITA
            </span>
            {role === "admin" && recognition && recStatus && (
              <span className={recStatus.ready ? "status-badge ok" : "status-badge muted"}>
                <CheckCircle2 size={14} aria-hidden="true" />
                {recStatus.ready
                  ? `MobileNetV2 siap · ${recStatus.detector.toUpperCase()} · ambang ${recStatus.threshold.toFixed(2)}`
                  : `MobileNetV2 siaga · ${recStatus.detector.toUpperCase()} · ambang ${recStatus.threshold.toFixed(2)}`}
              </span>
            )}
          </div>

          {"students" in data ? (
            <>
              <div className="account-metrics">
                <div className="account-stat">
                  <span>Mahasiswa terdaftar</span>
                  <strong>{data.students}</strong>
                </div>
                {recognition ? (
                  <div className="account-stat">
                    <span>Profil wajah aktif</span>
                    <strong>{recStatus ? recStatus.enrolled_count : "—"}</strong>
                  </div>
                ) : (
                  <div className="account-stat">
                    <span>Akun aktif</span>
                    <strong>{data.active}</strong>
                  </div>
                )}
                <div className="account-stat">
                  <span>Hadir hari ini</span>
                  <strong>{data.present}</strong>
                </div>
                <div className="account-stat">
                  <span>{recognition ? "Akun aktif" : "Menunggu aktivasi"}</span>
                  <strong>{recognition ? data.active : data.pending}</strong>
                </div>
              </div>

              <div className="action-grid">
                {recognition && (
                  <Link href="/admin/absensi" className="action-card primary">
                    <div className="action-card-icon">
                      <UserCheck size={22} aria-hidden="true" />
                    </div>
                    <div>
                      <h2>Mulai absensi live</h2>
                      <p>Pindai wajah mahasiswa secara langsung dengan kamera dan catat kehadiran harian WITA.</p>
                    </div>
                    <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                  </Link>
                )}

                {recognition && (
                  <Link href="/admin/registrasi-kamera" className="action-card">
                    <div className="action-card-icon">
                      <Camera size={22} aria-hidden="true" />
                    </div>
                    <div>
                      <h2>Registrasi wajah kamera</h2>
                      <p>Ambil 12 sampel wajah mahasiswa untuk menyimpan referensi fitur MobileNetV2.</p>
                    </div>
                    <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                  </Link>
                )}

                <Link href="/admin/mahasiswa" className="action-card">
                  <div className="action-card-icon">
                    <Users size={22} aria-hidden="true" />
                  </div>
                  <div>
                    <h2>Kelola mahasiswa</h2>
                    <p>Tambah anggota, koreksi NIM/nama, cek status profil wajah, dan kelola akses akun.</p>
                  </div>
                  <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                </Link>

                <Link href="/admin/riwayat" className="action-card">
                  <div className="action-card-icon">
                    <CalendarCheck2 size={22} aria-hidden="true" />
                  </div>
                  <div>
                    <h2>Riwayat & ekspor WITA</h2>
                    <p>Periksa daftar kehadiran per tanggal WITA, skor kemiripan Cosine, dan unduh CSV.</p>
                  </div>
                  <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                </Link>
              </div>

              <div className="recent-panel">
                <div className="recent-head">
                  <h2>Kehadiran terbaru hari ini</h2>
                  <Link href="/admin/riwayat" className="account-back" style={{ marginBottom: 0 }}>
                    Lihat semua riwayat
                  </Link>
                </div>
                {recent.length === 0 ? (
                  <p className="account-note">Belum ada mahasiswa yang tercatat hadir hari ini.</p>
                ) : (
                  <div className="student-table-wrap">
                    <table className="history-table">
                      <thead>
                        <tr>
                          <th scope="col">Mahasiswa</th>
                          <th scope="col">Waktu WITA</th>
                          <th scope="col">Cosine</th>
                          <th scope="col">Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {recent.map((row) => (
                          <tr key={row.nim + row.recorded_at}>
                            <td>
                              <strong>{row.name}</strong>
                              <span>{row.nim}</span>
                            </td>
                            <td>{timeShort.format(new Date(row.recorded_at))} WITA</td>
                            <td>{typeof row.confidence === "number" ? row.confidence.toFixed(4) : "—"}</td>
                            <td>
                              <span className="history-present">Hadir</span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {mobileDemo && !recognition && (
                <div className="account-notice">
                  <h2>Registrasi wajah (simulasi contoh)</h2>
                  <p>Simulasi pendaftaran melalui HP untuk akun contoh TEST-*. Tidak menggunakan foto.</p>
                  <Link className="account-primary" href="/admin/registrasi-wajah" style={{ marginTop: ".65rem" }}>
                    Kelola registrasi contoh
                  </Link>
                </div>
              )}
            </>
          ) : (
            <>
              <div className="account-profile">
                <UserRound size={32} aria-hidden="true" />
                <div>
                  <h2>{data.account.name}</h2>
                  <p>NIM {data.account.nim}</p>
                  <p>Akun mahasiswa aktif</p>
                </div>
                <div>
                  <h2>Kehadiran hari ini</h2>
                  <p>
                    {data.recorded_at
                      ? "Hadir · " + timeShort.format(new Date(data.recorded_at)) + " WITA"
                      : "Belum ada catatan kehadiran"}
                  </p>
                </div>
              </div>
              <div className="action-grid">
                <Link href="/mahasiswa/riwayat" className="action-card primary">
                  <div className="action-card-icon">
                    <CalendarCheck2 size={22} aria-hidden="true" />
                  </div>
                  <div>
                    <h2>Riwayat kehadiran saya</h2>
                    <p>Cek catatan kehadiran harian Anda berdasarkan tanggal WITA.</p>
                  </div>
                  <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                </Link>
                {mobileDemo && data.account.nim?.startsWith("TEST-") && (
                  <Link href="/mahasiswa/registrasi-wajah" className="action-card">
                    <div className="action-card-icon">
                      <Camera size={22} aria-hidden="true" />
                    </div>
                    <div>
                      <h2>Registrasi contoh</h2>
                      <p>Simulasi pendaftaran wajah akun TEST-* tanpa foto.</p>
                    </div>
                    <ArrowRight size={18} aria-hidden="true" className="action-arrow" />
                  </Link>
                )}
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
