"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, CheckCircle2, Copy, Search, Trash2, UserPlus } from "lucide-react";
import { accountRequest, AccountError, errorMessage, validToken } from "../../client";
import { isProfileList, type ProfileItem } from "../../recognition-client";

type Status = "unregistered" | "pending" | "active" | "disabled";
type Student = { student_id: number; nim: string; name: string; status: Status };
const labels: Record<Status, string> = {
  unregistered: "Belum diundang",
  pending: "Menunggu aktivasi",
  active: "Aktif",
  disabled: "Nonaktif",
};

function isStudent(row: unknown): row is Student {
  if (!row || typeof row !== "object") return false;
  const value = row as Record<string, unknown>;
  return (
    typeof value.student_id === "number" &&
    Number.isSafeInteger(value.student_id) &&
    value.student_id > 0 &&
    typeof value.nim === "string" &&
    typeof value.name === "string" &&
    typeof value.status === "string" &&
    Object.hasOwn(labels, value.status)
  );
}

function isList(value: unknown): value is { items: Student[]; has_more: boolean } {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return Array.isArray(row.items) && row.items.every(isStudent) && typeof row.has_more === "boolean";
}

export default function StudentsManager({ recognition = false }: { recognition?: boolean }) {
  const [rows, setRows] = useState<Student[]>([]);
  const [profiles, setProfiles] = useState<Record<number, ProfileItem>>({});
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [offset, setOffset] = useState(0);
  const [more, setMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [createdId, setCreatedId] = useState<number | null>(null);
  const [editing, setEditing] = useState<Student | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [link, setLink] = useState("");
  const request = useRef<AbortController | null>(null);
  const pending = useRef(false);

  const handleError = useCallback((cause: unknown) => {
    if (cause instanceof AccountError && cause.status === 401) {
      window.location.replace("/masuk");
      return;
    }
    if (cause instanceof AccountError && cause.status === 403) {
      window.location.replace("/mahasiswa");
      return;
    }
    setError(errorMessage(cause));
  }, []);

  const load = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoading(true);
    setRows([]);
    setMore(false);
    setError("");
    try {
      const qs = new URLSearchParams({ q: filter, offset: String(offset) });
      const result = await accountRequest("admin/students?" + qs, undefined, controller.signal);
      if (controller.signal.aborted) return;
      if (!isList(result)) throw new Error();
      setRows(result.items);
      setMore(result.has_more);

      if (recognition) {
        accountRequest("admin/face-profiles?" + qs, undefined, controller.signal)
          .then((raw) => {
            if (controller.signal.aborted || !isProfileList(raw)) return;
            const map: Record<number, ProfileItem> = {};
            for (const item of raw.items) map[item.student_id] = item;
            setProfiles(map);
          })
          .catch(() => {});
      }
    } catch (cause) {
      if (!controller.signal.aborted) handleError(cause);
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }, [filter, offset, recognition, handleError]);

  useEffect(() => {
    void load();
    return () => request.current?.abort();
  }, [load]);

  useEffect(() => {
    const refresh = () => {
      if (!document.hidden && !pending.current) {
        setLink("");
        void load();
      }
    };
    const hide = () => {
      setLink("");
      setRows([]);
    };
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) refresh();
    };
    window.addEventListener("pageshow", restore);
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("pagehide", hide);
    const timer = window.setInterval(refresh, 60_000);
    return () => {
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", restore);
      window.clearInterval(timer);
    };
  }, [load]);

  async function mutate(action: () => Promise<unknown>, message: string, purpose?: "activate" | "reset", previousPage = false) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    setCreatedId(null);
    setLink("");
    try {
      const result = await action();
      if (purpose) {
        if (!result || typeof result !== "object" || !("link" in result) || typeof result.link !== "string") {
          throw new Error();
        }
        const [path, raw, ...rest] = result.link.split("#");
        if (rest.length || path !== (purpose === "activate" ? "/aktivasi" : "/aktivasi?purpose=reset") || !validToken(raw ?? "")) {
          throw new Error();
        }
        setLink(window.location.origin + result.link);
      } else if (isStudent(result) && !editing) {
        setCreatedId(result.student_id);
      }
      setNotice(message);
      setFormOpen(false);
      setEditing(null);
      if (previousPage) setOffset(Math.max(0, offset - 25));
      else await load();
    } catch (cause) {
      handleError(cause);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  function removeStudent(row: Student) {
    if (!window.confirm(
      `Hapus permanen ${row.name} (NIM ${row.nim})?\n\nAkun, profil wajah, dan seluruh riwayat absensinya ikut terhapus. Tindakan ini tidak dapat dibatalkan.`,
    )) return;
    void mutate(async () => {
      try {
        return await accountRequest(`admin/students/${row.student_id}`, undefined, undefined, "DELETE");
      } catch (cause) {
        if (cause instanceof AccountError && cause.status === 404) {
          throw new AccountError(404, "Mahasiswa tidak ditemukan. Muat ulang daftar.");
        }
        if (cause instanceof AccountError && cause.status === 409) {
          throw new AccountError(409, "Mahasiswa masih terkait data lain. Tidak ada data yang dihapus.");
        }
        throw cause;
      }
    }, "Mahasiswa berhasil dihapus.", undefined, offset > 0 && rows.length === 1 && !more);
  }

  const disabled = busy || loading;

  return (
    <section className="account-dashboard">
      <div className="account-dashboard-head">
        <div>
          <h1>Mahasiswa</h1>
          <p>Kelola data mahasiswa, status profil wajah MobileNetV2, dan undangan akun.</p>
        </div>
        <button
          className="account-primary"
          disabled={disabled}
          onClick={() => {
            setEditing(null);
            setFormOpen(true);
            setLink("");
            setCreatedId(null);
          }}
        >
          <UserPlus size={18} aria-hidden="true" /> Tambah mahasiswa
        </button>
      </div>

      <form
        className="student-search"
        onSubmit={(e) => {
          e.preventDefault();
          setLink("");
          setOffset(0);
          setFilter(query.trim());
          if (filter === query.trim() && offset === 0) void load();
        }}
      >
        <label>
          Cari nama atau NIM
          <input value={query} onChange={(e) => setQuery(e.target.value)} maxLength={120} placeholder="Ketik nama atau NIM..." />
        </label>
        <button disabled={busy}>
          <Search size={17} aria-hidden="true" /> Cari
        </button>
      </form>

      {formOpen && (
        <form
          className="account-form student-edit"
          key={editing?.student_id ?? "new"}
          onSubmit={(e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget);
            const body = {
              nim: String(data.get("nim") ?? "").trim(),
              name: String(data.get("name") ?? "").trim(),
            };
            if (
              editing &&
              editing.nim !== body.nim &&
              editing.status !== "unregistered" &&
              !window.confirm(
                "Perubahan NIM menonaktifkan akses akun. Mahasiswa harus diundang untuk aktivasi ulang. Lanjutkan?",
              )
            ) {
              return;
            }
            void mutate(
              () =>
                editing
                  ? accountRequest("admin/students/" + editing.student_id, body, undefined, "PATCH")
                  : accountRequest("admin/students", body),
              "Data mahasiswa disimpan.",
            );
          }}
        >
          <h2>{editing ? "Koreksi data" : "Tambah mahasiswa"}</h2>
          <label>
            NIM
            <input name="nim" defaultValue={editing?.nim} required maxLength={100} disabled={busy} />
          </label>
          <label>
            Nama lengkap
            <input name="name" defaultValue={editing?.name} required maxLength={120} disabled={busy} />
          </label>
          <div className="student-actions">
            <button className="account-primary" disabled={busy}>
              Simpan
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setFormOpen(false);
                setEditing(null);
              }}
            >
              Batal
            </button>
          </div>
        </form>
      )}

      {error && (
        <div role="alert" className="account-error">
          {error}{" "}
          <button disabled={busy} onClick={() => void load()}>
            Muat ulang
          </button>
        </div>
      )}

      {notice && (
        <div role="status" className="account-notice live-banner-ok">
          <CheckCircle2 size={18} aria-hidden="true" />
          <span>{notice}</span>
          {recognition && createdId !== null && (
            <Link href={`/admin/registrasi-kamera?student=${createdId}`} className="account-primary" style={{ marginLeft: "auto" }}>
              <Camera size={16} aria-hidden="true" /> Daftarkan wajah sekarang
            </Link>
          )}
        </div>
      )}

      {link && (
        <div className="account-notice student-invite">
          <h2>Tautan pribadi · berlaku 24 jam</h2>
          <p>Salin dan berikan kepada mahasiswa yang bersangkutan. Jangan publikasikan tautan.</p>
          <input aria-label="Tautan akun" readOnly value={link} onFocus={(e) => e.target.select()} />
          <div className="student-actions">
            <button
              onClick={() =>
                void navigator.clipboard
                  .writeText(link)
                  .then(() => setNotice("Tautan tersalin."))
                  .catch(() => setNotice("Salin tautan secara manual."))
              }
            >
              <Copy size={16} aria-hidden="true" /> Salin
            </button>
            <button onClick={() => setLink("")}>Tutup</button>
          </div>
        </div>
      )}

      {loading ? (
        <p role="status">Memuat daftar…</p>
      ) : !rows.length ? (
        <div className="account-notice">
          <h2>Belum ada data mahasiswa</h2>
          <p>Tekan Tambah mahasiswa untuk mendaftarkan anggota kelompok sebelum registrasi wajah.</p>
        </div>
      ) : (
        <div className="student-table-wrap">
          <table className="student-table">
            <thead>
              <tr>
                <th scope="col">Mahasiswa</th>
                {recognition && <th scope="col">Profil wajah</th>}
                <th scope="col">Status akun</th>
                <th scope="col">Tindakan</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const prof = profiles[row.student_id];
                return (
                  <tr key={row.student_id}>
                    <td>
                      <strong>{row.name}</strong>
                      <span>{row.nim}</span>
                    </td>
                    {recognition && (
                      <td>
                        {prof?.has_profile ? (
                          <span className={prof.compatible ? "status-badge ok" : "status-badge warn"}>
                            {prof.compatible ? `Terdaftar (${prof.sample_count})` : "Perlu daftar ulang"}
                          </span>
                        ) : (
                          <span className="status-badge muted">Belum ada</span>
                        )}
                      </td>
                    )}
                    <td>{labels[row.status]}</td>
                    <td>
                      <div className="student-actions">
                        {recognition && (
                          <Link
                            href={`/admin/registrasi-kamera?student=${row.student_id}`}
                            className="account-primary"
                          >
                            <Camera size={15} aria-hidden="true" />{" "}
                            {prof?.has_profile ? "Daftar ulang wajah" : "Daftarkan wajah"}
                          </Link>
                        )}
                        <button
                          disabled={disabled}
                          onClick={() => {
                            setEditing(row);
                            setFormOpen(true);
                            setLink("");
                          }}
                        >
                          Koreksi
                        </button>
                        <button
                          disabled={disabled}
                          onClick={() => {
                            const reset = row.status === "active";
                            if (
                              !window.confirm(
                                reset
                                  ? "Buat tautan reset baru untuk " + row.name + "?"
                                  : "Buat undangan aktivasi baru untuk " + row.name + "? Tautan lama tidak berlaku.",
                              )
                            ) {
                              return;
                            }
                            void mutate(
                              () =>
                                accountRequest(
                                  "admin/students/" + row.student_id + "/" + (reset ? "reset" : "invitations"),
                                  {},
                                ),
                              "Tautan berhasil dibuat.",
                              reset ? "reset" : "activate",
                            );
                          }}
                        >
                          {row.status === "active"
                            ? "Reset sandi"
                            : row.status === "disabled"
                              ? "Undang ulang"
                              : "Buat undangan"}
                        </button>
                        {(row.status === "active" || row.status === "pending") && (
                          <button
                            disabled={disabled}
                            onClick={() => {
                              if (
                                window.confirm(
                                  "Nonaktifkan akun " + row.name + "? Semua sesi dan undangan dicabut.",
                                )
                              ) {
                                void mutate(
                                  () => accountRequest("admin/students/" + row.student_id + "/disable", {}),
                                  "Akun dinonaktifkan.",
                                );
                              }
                            }}
                          >
                            Nonaktifkan
                          </button>
                        )}
                        <button
                          type="button"
                          className="student-delete"
                          disabled={disabled}
                          aria-label={`Hapus mahasiswa ${row.name}`}
                          onClick={() => removeStudent(row)}
                        >
                          <Trash2 size={15} aria-hidden="true" /> Hapus
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <div className="student-actions">
        <button
          disabled={disabled || offset === 0}
          onClick={() => {
            setLink("");
            setOffset(Math.max(0, offset - 25));
          }}
        >
          Sebelumnya
        </button>
        <button
          disabled={disabled || !more}
          onClick={() => {
            setLink("");
            setOffset(offset + 25);
          }}
        >
          Berikutnya
        </button>
      </div>
    </section>
  );
}
