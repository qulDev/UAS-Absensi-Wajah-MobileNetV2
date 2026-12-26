import { ApiError } from "../api";

export const scenarios = {
  dikenali: "Satu wajah terdaftar",
  orang_lain: "Mahasiswa contoh lain",
  asing: "Wajah tidak dikenal",
  kosong: "Tanpa wajah",
  ganda: "Lebih dari satu wajah",
  model_gagal: "Model tidak tersedia",
} as const;
export type Scenario = keyof typeof scenarios;
export const resultLabels = {
  hadir: "Hadir (contoh)",
  sudah_absen: "Sudah absen (contoh)",
  tidak_dikenali: "Tidak dikenali",
  tanpa_wajah: "Tidak ada wajah",
  banyak_wajah: "Banyak wajah",
  belum_stabil: "Belum stabil",
} as const;
type Status = keyof typeof resultLabels;
type Entry = { name: string; recorded_at: string };
export type ScanResult = { simulation: true; message: string } & (
  ({ status: "hadir" | "sudah_absen" } & Entry) |
  { status: Exclude<Status, "hadir" | "sudah_absen"> }
);
export type Session = { simulation: true; session_id: string; expires_in: number; candidate_count: number };
export type History = { simulation: true; date: string; items: Entry[] };

const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const witaDay = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Makassar", year: "numeric", month: "2-digit", day: "2-digit" });
const witaClock = new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Makassar", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });

export function witaDate(date = new Date()): string {
  const parts = witaDay.formatToParts(date);
  return ["year", "month", "day"].map(kind => parts.find(part => part.type === kind)?.value).join("-");
}
export function formatWita(value: string): string { return witaClock.format(new Date(value)) + " WITA"; }

function validDate(day: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return false;
  const timestamp = new Date(day + "T00:00:00Z");
  return Number.isFinite(timestamp.getTime()) && timestamp.toISOString().slice(0, 10) === day;
}
function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function entry(value: unknown): value is Entry {
  return isObject(value) && typeof value.name === "string" && value.name.length > 0 &&
    typeof value.recorded_at === "string" && /(?:Z|[+-]\d{2}:\d{2})$/.test(value.recorded_at) &&
    Number.isFinite(Date.parse(value.recorded_at));
}
function ensure(condition: unknown): asserts condition {
  if (!condition) throw new ApiError(502, "Respons simulasi tidak sesuai kontrak.");
}
function message(error: unknown) {
  return error instanceof ApiError ? error.message : "Pemindaian gagal. Periksa riwayat sebelum mencoba lagi.";
}

type RequestFn = (path: string, init: RequestInit) => Promise<Response>;

export class AttendanceClient {
  constructor(private readonly fetcher: RequestFn = (path, init) => fetch(path, init)) {}

  private async request(path: string, init: RequestInit = {}) {
    const timeout = AbortSignal.timeout(8000);
    const signal = init.signal ? AbortSignal.any([init.signal, timeout]) : timeout;
    const headers = new Headers(init.headers);
    headers.set("X-Demo-Action", "1");
    let response: Response;
    try {
      response = await this.fetcher("/api/attendance" + path, {
        ...init, headers, signal, cache: "no-store", credentials: "same-origin",
      });
    } catch {
      throw new ApiError(0, "Koneksi gagal. Periksa riwayat sebelum mencoba lagi.");
    }
    if (!response.ok) {
      const body: unknown = await response.json().catch(() => null);
      throw new ApiError(response.status, isObject(body) && typeof body.detail === "string" ?
        body.detail : "API simulasi belum tersedia.");
    }
    return response;
  }

  private async data(path: string, init?: RequestInit): Promise<Record<string, unknown>> {
    const response = await this.request(path, init);
    const value: unknown = await response.json().catch(() => null);
    ensure(isObject(value) && value.simulation === true);
    return value;
  }

  async start(): Promise<Session> {
    const data = await this.data("/sessions", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: "{}",
    });
    ensure(typeof data.session_id === "string" && uuid.test(data.session_id) &&
      typeof data.expires_in === "number" && Number.isInteger(data.expires_in) &&
      data.expires_in > 0 && data.expires_in <= 300 &&
      typeof data.candidate_count === "number" && Number.isInteger(data.candidate_count) &&
      data.candidate_count >= 0 && data.candidate_count <= 2);
    return { simulation: true, session_id: data.session_id, expires_in: data.expires_in, candidate_count: data.candidate_count };
  }

  async scan(sessionId: string, scenario: Scenario, signal?: AbortSignal): Promise<ScanResult> {
    ensure(uuid.test(sessionId) && Object.hasOwn(scenarios, scenario));
    const response = await this.request("/demo-frames/" + scenario, { signal });
    const frame = await response.blob();
    if (frame.type !== "image/png" || frame.size === 0 || frame.size > 2 * 1024 * 1024) {
      throw new ApiError(422, "Bingkai sintetis tidak valid.");
    }
    signal?.throwIfAborted();
    const data = await this.data("/scan", {
      method: "POST", body: frame, signal, headers: {
        "Content-Type": "image/png", "X-Scan-Session": sessionId, "X-Frame-Id": crypto.randomUUID(),
      },
    });
    const { status, message } = data;
    ensure(typeof status === "string" && Object.hasOwn(resultLabels, status) && typeof message === "string");
    if (status === "hadir" || status === "sudah_absen") {
      ensure(entry(data));
      return { simulation: true, status, message, name: data.name, recorded_at: data.recorded_at };
    }
    ensure(!("name" in data) && !("recorded_at" in data));
    return { simulation: true, status: status as Exclude<Status, "hadir" | "sudah_absen">, message };
  }

  async stop(sessionId: string): Promise<void> {
    ensure(uuid.test(sessionId));
    const result = await this.data("/sessions/" + sessionId, { method: "DELETE", keepalive: true });
    ensure(result.ok === true);
  }

  async history(day: string, signal?: AbortSignal): Promise<History> {
    if (!validDate(day)) throw new ApiError(422, "Tanggal tidak valid.");
    const data = await this.data("?date=" + day, { signal });
    ensure(data.date === day && Array.isArray(data.items) &&
      data.items.every((item: unknown) => entry(item) && witaDate(new Date(item.recorded_at)) === day));
    return { simulation: true, date: day, items: data.items.map((item: Entry) => ({ name: item.name, recorded_at: item.recorded_at })) };
  }
}

type Phase = "idle" | "starting" | "ready" | "sending" | "stopping";
type Snapshot = { phase: Phase; session: Session | null; result: ScanResult | null; error: string };
type Transport = Pick<AttendanceClient, "start" | "scan" | "stop">;

export class ScanController {
  private view: Snapshot = { phase: "idle", session: null, result: null, error: "" };
  private session: Session | null = null;
  private pending: Promise<void> | null = null;
  private aborter: AbortController | null = null;
  private generation = 0;
  private listeners = new Set<() => void>();
  constructor(private readonly client: Transport) {}
  snapshot = () => this.view;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };

  private update(change: Partial<Snapshot>) {
    this.view = { ...this.view, ...change };
    this.listeners.forEach(listener => listener());
  }
  private track(operation: Promise<void>) {
    this.pending = operation;
    return operation.finally(() => { if (this.pending === operation) this.pending = null; });
  }

  start = async () => {
    if (this.view.phase !== "idle") return;
    const generation = ++this.generation;
    this.update({ phase: "starting", session: null, result: null, error: "" });
    return this.track((async () => {
      try {
        this.session = await this.client.start();
        if (generation === this.generation) this.update({ phase: "ready", session: this.session });
      } catch (error) {
        if (generation === this.generation) this.update({ phase: "idle", error: message(error) });
      }
    })());
  };

  scan = async (scenario: Scenario) => {
    if (this.view.phase !== "ready" || !this.session) return;
    const generation = this.generation, id = this.session.session_id;
    const aborter = new AbortController();
    this.aborter = aborter;
    this.update({ phase: "sending", result: null, error: "" });
    return this.track((async () => {
      try {
        const result = await this.client.scan(id, scenario, aborter.signal);
        if (generation === this.generation) this.update({ phase: "ready", result });
      } catch (error) {
        if (generation !== this.generation) return;
        if (error instanceof ApiError && error.status === 401) {
          this.session = null;
          this.update({ phase: "idle", session: null, error: message(error) });
        } else this.update({ phase: "ready", error: message(error) });
      } finally {
        if (this.aborter === aborter) this.aborter = null;
      }
    })());
  };

  stop = async (notice = "") => {
    if (this.view.phase === "idle" || this.view.phase === "stopping") return;
    ++this.generation;
    this.update({ phase: "stopping", result: null, error: "" });
    this.aborter?.abort();
    await this.pending;
    const session = this.session;
    this.session = null;
    let error = notice;
    if (session) {
      try { await this.client.stop(session.session_id); }
      catch (cause) {
        if (!(cause instanceof ApiError && cause.status === 401)) {
          error = "Sesi dihentikan di halaman ini. Server belum dapat dikonfirmasi; sesi akan kedaluwarsa. Periksa riwayat.";
        }
      }
    }
    this.update({ phase: "idle", session: null, error });
  };
}

