"use client";

import { useEffect, useState } from "react";
import { Copy, LogOut, RefreshCw, UserPlus } from "lucide-react";
import { api, ApiError } from "../api";
import { AdminNav } from "../admin-nav";

type Student = { student_id: number; code: string; id: string | null; status: string };
const labels: Record<string, string> = {
  baru: "Belum diundang", diundang: "Undangan tersedia", menunggu_persetujuan: "Menunggu persetujuan",
  mengambil_sampel: "Mengambil sampel", verifikasi: "Verifikasi", menunggu_admin: "Perlu ditinjau",
  disetujui_demo: "Disetujui dalam simulasi", dicabut: "Dicabut", ditolak: "Ditolak",
  dibatalkan: "Dibatalkan", kedaluwarsa: "Kedaluwarsa",
};

export default function Students() {
  const [rows, setRows] = useState<Student[]>([]);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [invite, setInvite] = useState({ code: "", url: "" });
  const [copied, setCopied] = useState(false);

  async function run(action?: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      if (action) await action();
      setRows(await api<Student[]>("admin/enrollments"));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) location.replace("/login");
      else setError((e as Error).message);
    } finally { setBusy(false); }
  }

  useEffect(() => { void run(); }, []);

  function issue(row: Student) {
    void run(async () => {
      const { link } = await api<{ link: string }>("enrollment-invitations", { student_id: row.student_id });
      setInvite({ code: row.code, url: location.origin + link });
      setCopied(false);
    });
  }

  function decide(row: Student, decision: string, checked = false) {
    void run(async () => {
      await api("admin/enrollments/" + row.id + "/decision", { student_id: row.student_id, decision, checked });
      if (row.code === invite.code) setInvite({ code: "", url: "" });
    });
  }

  return <><AdminNav current="students" /><section className="stack roster">
    <div className="line">
      <h1>Mahasiswa contoh</h1>
      <button disabled={busy} onClick={async () => {
        setBusy(true);
        try {
          await api("login", undefined, "DELETE");
          location.replace("/login");
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) location.replace("/login");
          else setError((e as Error).message);
          setBusy(false);
        }
      }}><LogOut size={17} />Keluar</button>
    </div>
    <p>Buat identitas sintetis, lalu buka undangannya di tab lain. Perbarui daftar untuk melihat hasil verifikasi.</p>
    <div className="actions">
      <button className="primary" disabled={busy} onClick={() => run(() => api("admin/students", {}))}>
        <UserPlus size={18} />Tambah mahasiswa contoh
      </button>
      <button disabled={busy} onClick={() => run()}><RefreshCw size={17} />{busy ? "Memuat…" : "Perbarui daftar"}</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {invite.url && rows.some(r => r.code === invite.code && r.status === "diundang") &&
      <div className="notice stack">
        <strong>Undangan pribadi · {invite.code}</strong>
        <p>Tautan hanya ditampilkan sekali dan berlaku 24 jam. Simpan sebelum meninggalkan halaman.</p>
        <input aria-label="Tautan undangan" readOnly value={invite.url} onFocus={e => e.target.select()} />
        <div className="actions">
          <button onClick={() => navigator.clipboard.writeText(invite.url).then(() => setCopied(true))
            .catch(() => setError("Pilih tautan dan salin secara manual."))}>
            <Copy size={16} />{copied ? "Tersalin" : "Salin tautan"}
          </button>
          <a href={invite.url} target="_blank" rel="noreferrer">Buka di tab baru</a>
        </div>
      </div>}
    {!busy && !error && !rows.length && <p className="notice">Belum ada mahasiswa contoh. Tambahkan satu untuk memulai.</p>}
    <ul>{rows.map(row => <li key={row.id ?? row.code} className="line">
      <div><strong>Mahasiswa · {row.code}</strong><p>{labels[row.status]}</p></div>
      {["baru", "ditolak", "dicabut", "dibatalkan", "kedaluwarsa"].includes(row.status) &&
        <button disabled={busy} onClick={() => issue(row)}>Buat undangan</button>}
      {row.status === "diundang" && <button disabled={busy} onClick={() => decide(row, "batalkan")}>Batalkan undangan</button>}
      {row.status === "menunggu_admin" && <form className="stack" onSubmit={e => {
        e.preventDefault();
        decide(row, "setujui", true);
      }}>
        <label><input type="checkbox" required />Identitas contoh sudah saya cocokkan.</label>
        <div className="actions">
          <button disabled={busy} className="primary">Setujui simulasi</button>
          <button type="button" disabled={busy} onClick={() => decide(row, "tolak")}>Minta daftar ulang</button>
        </div>
      </form>}
      {row.status === "disetujui_demo" && <button disabled={busy} onClick={() => decide(row, "cabut")}>Cabut persetujuan</button>}
    </li>)}</ul>
  </section></>;
}
