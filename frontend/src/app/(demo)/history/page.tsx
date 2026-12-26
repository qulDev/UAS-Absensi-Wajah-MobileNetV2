"use client";

import { useEffect, useMemo, useState } from "react";
import { CalendarDays, ClipboardList, RefreshCw } from "lucide-react";
import { AdminNav } from "../admin-nav";
import { AttendanceClient, formatWita, witaDate, type History } from "../attendance/client";

export default function HistoryPage() {
  const client = useMemo(() => new AttendanceClient(), []);
  const [draft, setDraft] = useState(witaDate);
  const [day, setDay] = useState(draft);
  const [refresh, setRefresh] = useState(0);
  const [data, setData] = useState<History | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const abort = new AbortController();
    let current = true;
    setData(null);
    setError("");
    setLoading(true);
    client.history(day, abort.signal).then(result => {
      if (current) setData(result);
    }).catch(cause => {
      if (current) setError(cause instanceof Error ? cause.message : "Riwayat tidak bisa dimuat.");
    }).finally(() => {
      if (current) setLoading(false);
    });
    return () => { current = false; abort.abort(); };
  }, [client, day, refresh]);

  function reload(date = day) {
    setData(null);
    setError("");
    setLoading(true);
    setDay(date);
    setRefresh(value => value + 1);
  }

  return <>
    <AdminNav current="history" />
    <section className="history-section stack" aria-labelledby="history-title">
      <div className="line">
        <div className="stack history-heading">
          <h1 id="history-title">Riwayat kehadiran</h1>
          <p>Catatan contoh yang disimpan server. Semua tanggal dan waktu mengikuti WITA.</p>
        </div>
        {data && <div className="history-total"><strong>{data.items.length}</strong><span>Hadir tercatat</span></div>}
      </div>
      <form className="history-filter" onSubmit={event => { event.preventDefault(); reload(draft); }}>
        <label><span><CalendarDays aria-hidden size={17} /> Tanggal WITA</span>
          <input required type="date" value={draft} onChange={event => setDraft(event.target.value)} />
        </label>
        <button className="primary" disabled={!draft || loading}><RefreshCw aria-hidden size={17} />{loading ? "Memuat…" : "Tampilkan"}</button>
        <button type="button" disabled={loading} onClick={() => { const today = witaDate(); setDraft(today); reload(today); }}>Hari ini</button>
      </form>
      {loading && <p role="status">Memuat riwayat contoh…</p>}
      {error && <div className="stack"><p role="alert">{error}</p><div className="actions">
        <button onClick={() => reload()}>Coba lagi</button><a href="/login">Masuk ulang</a>
      </div></div>}
      {data && <div className="history-records" aria-live="polite">
        <div className="line history-records-header"><strong>Catatan tanggal {data.date}</strong><span>Simulasi lokal</span></div>
        {data.items.length === 0 ?
          <div className="history-empty"><ClipboardList aria-hidden size={34} strokeWidth={1.4} /><strong>Belum ada kehadiran contoh</strong>
            <p>Tidak ada catatan yang diterima server pada tanggal ini.</p><a href="/attendance">Buka pemindaian</a>
          </div> :
          <table className="history-table">
            <thead><tr><th scope="col">Mahasiswa contoh</th><th scope="col">Waktu WITA</th><th scope="col">Status</th></tr></thead>
            <tbody>{data.items.map((item, index) => <tr key={item.name + item.recorded_at + index}>
              <td>{item.name}</td><td>{formatWita(item.recorded_at)}</td><td><span className="history-present">Hadir</span></td>
            </tr>)}</tbody>
          </table>}
      </div>}
    </section>
  </>;
}
