export type Role = "admin" | "student";
export type Account = {
  role: Role; student_id: number | null; username: string | null;
  name: string | null; nim: string | null;
};
export type DashboardData =
  | { account: Account & { role: "admin" }; date: string; students: number; active: number; pending: number; present: number }
  | { account: Account & { role: "student" }; date: string; recorded_at: string | null };

export class AccountError extends Error {
  constructor(public status: number, message: string) { super(message); }
}
export function homeFor(role: Role) {
  return role === "admin" ? "/admin" : "/mahasiswa";
}
export function isAccount(value: unknown): value is Account {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return row.role === "admin"
    ? typeof row.username === "string" && row.student_id === null && row.name === null && row.nim === null
    : row.role === "student" && typeof row.student_id === "number" &&
       typeof row.name === "string" && typeof row.nim === "string" && row.username === null;
}
export function isDashboard(value: unknown): value is DashboardData {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  if (!isAccount(row.account) || typeof row.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(row.date)) return false;
  return row.account.role === "admin" ? ["students", "active", "pending", "present"].every(key =>
    typeof row[key] === "number" && Number.isSafeInteger(row[key]) && (row[key] as number) >= 0)
    : !("students" in row) && !("active" in row) && !("pending" in row) && !("present" in row) &&
      (row.recorded_at === null || (typeof row.recorded_at === "string" && Number.isFinite(Date.parse(row.recorded_at))));
}
export function validToken(value: string) { return /^[A-Za-z0-9_-]{43}$/.test(value); }

export async function accountRequest(path: string, body?: object, signal?: AbortSignal, method?: "PATCH" | "DELETE"): Promise<unknown> {
  const timeout = AbortSignal.timeout(10000);
  const response = await fetch("/api/v1/" + path, {
    method: method ?? (body === undefined ? "GET" : "POST"),
    headers: { "X-UAS-Action": "1", "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "same-origin", cache: "no-store",
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  }).catch(() => { throw new AccountError(0, "Koneksi gagal. Coba lagi."); });
  if (!response.ok) {
    const messages: Record<number, string> = {
      400: "Tautan sudah tidak berlaku. Hubungi admin.",
      401: "Akun atau sesi tidak valid. Silakan masuk kembali.",
      403: "Akses tidak diizinkan.", 404: "Fitur akun belum diaktifkan.",
      409: "Data atau status akun bertentangan. Periksa NIM dan status akun.",
      422: "Periksa kembali isian Anda.", 429: "Terlalu banyak percobaan. Tunggu sebentar.",
      503: "Database belum siap. Coba lagi nanti.",
    };
    throw new AccountError(response.status, messages[response.status] ?? "Permintaan gagal. Coba lagi.");
  }
  return response.json().catch(() => { throw new AccountError(502, "Respons server tidak valid."); });
}
export function errorMessage(error: unknown) {
  return error instanceof AccountError ? error.message : "Terjadi kesalahan. Coba lagi.";
}

export type HistoryEntry = { recorded_at: string };
export type AdminHistoryEntry = HistoryEntry & { attendance_id: string; name: string; nim: string; confidence?: number };
export type AccountHistory = { date: string; items: HistoryEntry[]; has_more?: boolean };
export function witaDate(value = new Date()) {
  const parts = new Intl.DateTimeFormat("en-CA", {timeZone:"Asia/Makassar",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(value);
  return ["year","month","day"].map(key=>parts.find(part=>part.type===key)?.value).join("-");
}
export function isAccountHistory(value: unknown, role: Role, date: string): value is AccountHistory {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string,unknown>;
  if (row.date !== date || !Array.isArray(row.items)) return false;
  if (role === "admin" ? typeof row.has_more !== "boolean" || row.items.length > 25 : "has_more" in row || row.items.length > 1) return false;
  return row.items.every((item:unknown)=>{
    if (!item || typeof item !== "object") return false;
    const entry = item as Record<string,unknown>;
    if (typeof entry.recorded_at !== "string" || !/(?:Z|[+-]\d{2}:\d{2})$/.test(entry.recorded_at) ||
        !Number.isFinite(Date.parse(entry.recorded_at)) || witaDate(new Date(entry.recorded_at)) !== date) return false;
    if (role === "admin") {
      const confOk = entry.confidence === undefined || (typeof entry.confidence === "number" && Number.isFinite(entry.confidence));
      return typeof entry.attendance_id === "string" && /^[1-9]\d{0,18}$/.test(entry.attendance_id) &&
        typeof entry.name === "string" && typeof entry.nim === "string" && confOk;
    }
    return Object.keys(entry).length === 1;
  });
}

function csvCell(value: string) {
  const safe = /^[=+\-@\t\r]/.test(value) ? "'" + value : value;
  return '"' + safe.replace(/"/g, '""') + '"';
}

export function buildAttendanceCsv(date: string, items: AdminHistoryEntry[]) {
  const clock = new Intl.DateTimeFormat("id-ID", {
    timeZone: "Asia/Makassar", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
  });
  const header = ["No", "Tanggal WITA", "NIM", "Nama", "Waktu WITA", "Skor Cosine", "Status"];
  const lines = items.map((row, idx) => [
    String(idx + 1),
    date,
    row.nim,
    row.name,
    clock.format(new Date(row.recorded_at)) + " WITA",
    typeof row.confidence === "number" ? row.confidence.toFixed(4) : "-",
    "Hadir",
  ]);
  return [header, ...lines].map(cols => cols.map(csvCell).join(",")).join("\r\n");
}
