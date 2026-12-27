import { validToken } from "./client";

export const states = {
  baru: "Belum diundang", diundang: "Menunggu undangan dibuka",
  menunggu_persetujuan: "Menunggu persetujuan", mengambil_sampel: "Pengambilan sampel",
  verifikasi: "Verifikasi contoh", menunggu_admin: "Menunggu tinjauan admin",
  disetujui_demo: "Disetujui (simulasi)", ditolak: "Ditolak", dibatalkan: "Dibatalkan",
  kedaluwarsa: "Kedaluwarsa",
} as const;
export type EnrollmentStatus = keyof typeof states;
export const openStates: EnrollmentStatus[] = ["diundang", "menunggu_persetujuan", "mengambil_sampel", "verifikasi", "menunggu_admin"];
export type Enrollment = {
  simulation: true; id: string | null; status: EnrollmentStatus; count: number;
  target: 20; pose: string | null; remaining: number; expires_at: string | null;
};
export type ReviewRow = Pick<Enrollment, "id" | "status" | "count" | "expires_at"> &
  { account_id: number; name: string; nim: string };
export type ReviewList = { simulation: true; items: ReviewRow[]; has_more: boolean };
export function isUUID(v: unknown): v is string {
  return typeof v === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
}
function isStatus(v: unknown): v is EnrollmentStatus {
  return typeof v === "string" && Object.hasOwn(states, v);
}
function isCount(v: unknown): v is number {
  return typeof v === "number" && Number.isInteger(v) && v >= 0 && v <= 20;
}
function isProcess(v: Record<string, unknown>) {
  return isStatus(v.status) && isCount(v.count) &&
    (v.status === "baru" ? v.id === null && v.expires_at === null :
      isUUID(v.id) && typeof v.expires_at === "string" && Number.isFinite(Date.parse(v.expires_at)));
}
export function isEnrollment(v: unknown): v is Enrollment {
  if (!v || typeof v !== "object") return false;
  const r = v as Record<string, unknown>;
  return r.simulation === true && isProcess(r) && r.target === 20 &&
    typeof r.remaining === "number" && Number.isInteger(r.remaining) && r.remaining >= 0 && r.remaining <= 3 &&
    (r.status === "mengambil_sampel" ? typeof r.pose === "string" && (r.count as number) < 20 :
      r.pose === null) && (r.status !== "verifikasi" || r.count === 20);
}
export function isReviewList(v: unknown): v is ReviewList {
  if (!v || typeof v !== "object") return false;
  const r = v as Record<string, unknown>;
  return r.simulation === true && typeof r.has_more === "boolean" && Array.isArray(r.items) &&
    r.items.length <= 25 && r.items.every((item: unknown) => {
      if (!item || typeof item !== "object") return false;
      const row = item as Record<string, unknown>;
      return isProcess(row) && typeof row.account_id === "number" && Number.isSafeInteger(row.account_id) &&
        row.account_id > 0 && typeof row.name === "string" && typeof row.nim === "string" && row.nim.startsWith("TEST-");
    });
}
export function invitationLink(v: unknown): string | null {
  const prefix = "/mahasiswa/registrasi-wajah#";
  if (!v || typeof v !== "object") return null;
  const r = v as Record<string, unknown>;
  return r.simulation === true && typeof r.link === "string" && r.link.startsWith(prefix) &&
    validToken(r.link.slice(prefix.length)) ? r.link : null;
}
