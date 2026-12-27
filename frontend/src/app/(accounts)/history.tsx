"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { CalendarDays, Download, RefreshCw, Trash2 } from "lucide-react";
import {
  accountRequest,
  AccountError,
  buildAttendanceCsv,
  errorMessage,
  homeFor,
  isAccountHistory,
  witaDate,
  type AccountHistory,
  type AdminHistoryEntry,
  type Role,
} from "./client";

const timeFormat = new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Makassar", timeStyle: "medium" });

export default function History({ role }: { role: Role }) {
  const [date, setDate] = useState(witaDate);
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<AccountHistory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const request = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setData(null);
    setError("");
    setLoading(true);
    try {
      const params = new URLSearchParams({ date });
      if (role === "admin") params.set("offset", String(offset));
      const result = await accountRequest(
        (role === "admin" ? "admin/attendance?" : "me/attendance?") + params,
        undefined,
        controller.signal,
      );
      if (controller.signal.aborted) return;
      if (!isAccountHistory(result, role, date)) throw new Error();
      setData(result);
    } catch (cause) {
      if (controller.signal.aborted) return;
      if (cause instanceof AccountError && cause.status === 401) {
        window.location.replace("/masuk");
        return;
      }
      if (cause instanceof AccountError && cause.status === 403) {
        window.location.replace(homeFor(role === "admin" ? "student" : "admin"));
        return;
      }
      setError(errorMessage(cause));
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }, [role, date, offset]);

  useEffect(() => {
    void load();
    const visible = () => {
      if (!document.hidden) void load();
    };
    const hide = () => {
      request.current?.abort();
      setData(null);
    };
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) void load();
    };
    document.addEventListener("visibilitychange", visible);
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", restore);
    const timer = window.setInterval(visible, 60_000);
    return () => {
      request.current?.abort();
      document.removeEventListener("visibilitychange", visible);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", restore);
      window.clearInterval(timer);
    };
  }, [load]);

  function choose(day: string) {
    if (day && day !== date) {
      setNotice("");
      request.current?.abort();
      setData(null);
      setLoading(true);
      setDate(day);
      setOffset(0);
    }
  }

  function page(next: number) {
    setNotice("");
    request.current?.abort();
    setData(null);
    setLoading(true);
    setOffset(next);
  }

  function exportCsv() {
    if (!data || role !== "admin" || !data.items.length) return;
    const csv = buildAttendanceCsv(data.date, data.items as AdminHistoryEntry[]);
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `absensi-wita-${data.date}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function removeAttendance(row: AdminHistoryEntry) {
    if (role !== "admin" || deleting !== null) return;
    if (!window.confirm(`Hapus kehadiran ${row.name} pada ${date} (WITA)? Jika hari ini, mahasiswa dapat absen kembali.`)) return;
    setDeleting(row.attendance_id);
    setError("");
    setNotice("");
    try {
      await accountRequest(`admin/attendance/${row.attendance_id}`, undefined, undefined, "DELETE");
      if (offset > 0 && data?.items.length === 1) page(Math.max(0, offset - 25));
      else await load();
      setNotice("Catatan kehadiran berhasil dihapus.");
    } catch (cause) {
      if (cause instanceof AccountError && cause.status === 401) window.location.replace("/masuk");
      else if (cause instanceof AccountError && cause.status === 404) setError("Catatan tidak ditemukan. Perbarui riwayat.");
      else setError(errorMessage(cause));
    } finally {
      setDeleting(null);
    }
  }

  return (
    <section className="account-dashboard">
      <div className="account-dashboard-head">
        <div>
          <h1>Riwayat kehadiran</h1>
          <p>
            {role === "admin"
              ? "Rekap kehadiran harian seluruh mahasiswa berdasarkan hari kalender WITA."
              : "Catatan kehadiran harian Anda berdasarkan hari kalender WITA."}
          </p>
        </div>
        {role === "admin" && data && data.items.length > 0 && (
          <button type="button" className="account-primary" disabled={deleting !== null} onClick={exportCsv}>
            <Download size={16} aria-hidden="true" /> Ekspor CSV
          </button>
        )}
      </div>

      <div className="history-filter">
        <label>
          <CalendarDays size={18} aria-hidden="true" /> Tanggal WITA
          <input type="date" value={date} disabled={deleting !== null} onChange={(e) => choose(e.target.value)} />
        </label>
        <button onClick={() => choose(witaDate())} disabled={date === witaDate() || deleting !== null}>
          Hari ini
        </button>
        <button disabled={loading || deleting !== null} onClick={() => void load()}>
          <RefreshCw size={17} aria-hidden="true" /> Perbarui
        </button>
      </div>

      {loading && <p role="status">Memuat riwayat…</p>}
      {notice && <p role="status" className="account-notice">{notice}</p>}
      {error && (
        <div role="alert" className="account-error">
          {error} <button onClick={() => void load()}>Coba lagi</button>
        </div>
      )}

      {data &&
        (data.items.length === 0 ? (
          <div className="account-notice">
            <h2>Belum ada catatan kehadiran</h2>
            <p>Tidak ada catatan pada tanggal {data.date} (WITA).</p>
          </div>
        ) : role === "admin" ? (
          <div className="student-table-wrap">
            <table className="history-table">
              <thead>
                <tr>
                  <th scope="col">Mahasiswa</th>
                  <th scope="col">Waktu WITA</th>
                  <th scope="col">Skor Cosine</th>
                  <th scope="col">Status</th>
                  <th scope="col">Tindakan</th>
                </tr>
              </thead>
              <tbody>
                {(data.items as AdminHistoryEntry[]).map((row) => (
                  <tr key={row.attendance_id}>
                    <td>
                      <strong>{row.name}</strong>
                      <span>{row.nim}</span>
                    </td>
                    <td>{timeFormat.format(new Date(row.recorded_at))} WITA</td>
                    <td>{typeof row.confidence === "number" ? row.confidence.toFixed(4) : "—"}</td>
                    <td>
                      <span className="history-present">Hadir</span>
                    </td>
                    <td>
                      <button type="button" className="history-delete" disabled={deleting !== null} onClick={() => void removeAttendance(row)} aria-label={`Hapus absensi ${row.name}`}>
                        <Trash2 size={15} aria-hidden="true" /> {deleting === row.attendance_id ? "Menghapus…" : "Hapus"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="account-profile history-personal">
            <div>
              <h2>Hadir</h2>
              <p>Waktu tercatat</p>
            </div>
            <strong>{timeFormat.format(new Date(data.items[0].recorded_at))} WITA</strong>
          </div>
        ))}

      {role === "admin" && data && (
        <div className="student-actions">
          <button disabled={offset === 0 || deleting !== null} onClick={() => page(Math.max(0, offset - 25))}>
            Sebelumnya
          </button>
          <button disabled={!data.has_more || deleting !== null} onClick={() => page(offset + 25)}>
            Berikutnya
          </button>
        </div>
      )}
    </section>
  );
}
