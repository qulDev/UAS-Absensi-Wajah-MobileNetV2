import { describe, expect, test } from "bun:test";
import { AttendanceClient, ScanController, witaDate, formatWita, type ScanResult } from "../src/app/(demo)/attendance/client";
import { ApiError } from "../src/app/(demo)/api";

const id = "8e46b203-1e98-4d33-9871-c0a22abc9db0";
const session = { simulation: true as const, session_id: id, expires_in: 300, candidate_count: 1 };
const pendingResult: ScanResult = { simulation: true, status: "belum_stabil", message: "Tunggu." };
const hadir: ScanResult = { simulation: true, status: "hadir", message: "Contoh tercatat.", name: "Contoh", recorded_at: "2026-12-26T16:00:00Z" };
const json = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

describe("kontrak API simulasi", () => {
  test("mulai, ambil bingkai server dan kirim byte dengan header sesi/UUID unik", async () => {
    const calls: Array<{ path: string; init: RequestInit }> = [];
    const body = new Uint8Array([1, 2, 3]);
    const client = new AttendanceClient(async (path, init) => {
      calls.push({ path, init });
      if (path.endsWith("/sessions")) return json(session);
      if (path.includes("/demo-frames/")) return new Response(body, { headers: { "Content-Type": "image/png" } });
      return json(hadir);
    });
    expect(await client.start()).toEqual(session);
    expect(await client.scan(id, "dikenali")).toEqual(hadir);
    await client.scan(id, "asing");
    expect(calls.map(c => c.path)).toEqual(["/api/attendance/sessions", "/api/attendance/demo-frames/dikenali", "/api/attendance/scan", "/api/attendance/demo-frames/asing", "/api/attendance/scan"]);
    expect(calls[0].init.method).toBe("POST");
    const first = new Headers(calls[2].init.headers), second = new Headers(calls[4].init.headers);
    expect(first.get("X-Demo-Action")).toBe("1");
    expect(first.get("X-Scan-Session")).toBe(id);
    expect(first.get("Content-Type")).toBe("image/png");
    expect(first.get("X-Frame-Id")).toMatch(/^[0-9a-f-]{36}$/);
    expect(first.get("X-Frame-Id")).not.toEqual(second.get("X-Frame-Id"));
    expect(new Uint8Array(await (calls[2].init.body as Blob).arrayBuffer())).toEqual(body);
  });

  test("gambar dari API yang bukan PNG tidak diunggah", async () => {
    let calls = 0;
    const client = new AttendanceClient(async () => { calls++; return new Response("bad", { headers: { "Content-Type": "text/html" } }); });
    await expect(client.scan(id, "dikenali")).rejects.toThrow("Bingkai sintetis");
    expect(calls).toBe(1);
  });

  test("pembatalan pengambilan bingkai mencegah POST terlambat", async () => {
    const frame = deferred<Response>();
    let calls = 0;
    const client = new AttendanceClient(async () => { calls++; return frame.promise; });
    const aborter = new AbortController();
    const scan = client.scan(id, "dikenali", aborter.signal);
    aborter.abort();
    frame.resolve(new Response("png", { headers: { "Content-Type": "image/png" } }));
    await expect(scan).rejects.toThrow();
    expect(calls).toBe(1);
  });

  test("respons non-simulasi atau status tidak dikenal ditolak", async () => {
    for (const result of [{ ...hadir, simulation: false }, { ...hadir, status: "lain" }, { ...hadir, recorded_at: "invalid" }]) {
      const client = new AttendanceClient(async path => path.includes("demo-frames") ?
        new Response("png", { headers: { "Content-Type": "image/png" } }) : json(result));
      await expect(client.scan(id, "dikenali")).rejects.toThrow("Respons simulasi");
    }
  });

  test("tolak hasil penolakan yang membawa identitas", async () => {
    const client = new AttendanceClient(async path => path.includes("demo-frames") ?
      new Response("png", { headers: { "Content-Type": "image/png" } }) : json({ ...pendingResult, name: "Contoh" }));
    await expect(client.scan(id, "dikenali")).rejects.toThrow("Respons simulasi");
  });

  test("status HTTP gagal dan sesi tidak sah dipertahankan", async () => {
    const client = new AttendanceClient(async () => json({ detail: "Sesi pindai tidak berlaku." }, 401));
    try { await client.start(); throw Error("Harus gagal"); }
    catch (error) { expect(error).toBeInstanceOf(ApiError); expect((error as ApiError).status).toBe(401); }
  });

  test("riwayat kosong valid, tanggal berbeda ditolak", async () => {
    const empty = { simulation: true, date: "2026-12-27", items: [] };
    const client = new AttendanceClient(async (path, init) => {
      expect(path).toBe("/api/attendance?date=2026-12-27");
      expect(new Headers(init.headers).get("X-Demo-Action")).toBe("1");
      return json(empty);
    });
    expect(await client.history("2026-12-27")).toEqual(empty);
    const wrong = new AttendanceClient(async () => json({ ...empty, date: "2026-12-26" }));
    await expect(wrong.history("2026-12-27")).rejects.toThrow("Respons simulasi");
    const badRow = new AttendanceClient(async () => json({ ...empty, items: [{ name: "Contoh", recorded_at: "2026-12-26T15:59:59Z" }] }));
    await expect(badRow.history("2026-12-27")).rejects.toThrow("Respons simulasi");
  });

  test("riwayat tanggal tidak valid gagal sebelum fetch", async () => {
    let called = false;
    const client = new AttendanceClient(async () => { called = true; return json({}); });
    await expect(client.history("2026-02-30")).rejects.toThrow("Tanggal");
    expect(called).toBe(false);
  });
});

describe("sesi pindai", () => {
  test("satu start dan satu scan aktif, hasil asli dipertahankan", async () => {
    const startup = deferred<typeof session>();
    const frame = deferred<ScanResult>();
    let starts = 0, scans = 0;
    const controller = new ScanController({ start: () => { starts++; return startup.promise; },
      scan: () => { scans++; return frame.promise; }, stop: async () => {} });
    const starting = controller.start();
    await controller.start();
    expect(starts).toBe(1);
    startup.resolve(session);
    await starting;
    expect(controller.snapshot().phase).toBe("ready");
    const sending = controller.scan("dikenali");
    await controller.scan("dikenali");
    expect(scans).toBe(1);
    frame.resolve(hadir);
    await sending;
    expect(controller.snapshot().result).toEqual(hadir);
  });

  test("hentikan saat request aktif, abaikan hasil terlambat", async () => {
    const frame = deferred<ScanResult>();
    let signal: AbortSignal | undefined;
    const stopped: string[] = [];
    const controller = new ScanController({ start: async () => session,
      scan: (_, __, requestSignal) => { signal = requestSignal; return frame.promise; },
      stop: async sessionId => { stopped.push(sessionId); } });
    await controller.start();
    const sending = controller.scan("dikenali");
    const stopping = controller.stop();
    expect(signal?.aborted).toBe(true);
    expect(controller.snapshot().phase).toBe("stopping");
    frame.resolve(hadir);
    await Promise.all([sending, stopping]);
    expect(stopped).toEqual([id]);
    expect(controller.snapshot().result).toBeNull();
    expect(controller.snapshot().phase).toBe("idle");
  });

  test("pembatalan saat sesi dibuat tetap menutup sesi dari server", async () => {
    const startup = deferred<typeof session>();
    const stopped: string[] = [];
    const controller = new ScanController({ start: () => startup.promise, scan: async () => pendingResult,
      stop: async sessionId => { stopped.push(sessionId); } });
    const starting = controller.start();
    const stopping = controller.stop();
    startup.resolve(session);
    await Promise.all([starting, stopping]);
    expect(stopped).toEqual([id]);
    expect(controller.snapshot().session).toBeNull();
  });

  test("kegagalan model bisa dicoba lagi, 401 mewajibkan sesi baru", async () => {
    let tries = 0;
    const controller = new ScanController({ start: async () => session, stop: async () => {},
      scan: async () => { if (++tries === 1) throw new ApiError(503, "Model gagal."); throw new ApiError(401, "Sesi berakhir."); } });
    await controller.start();
    await controller.scan("model_gagal");
    expect(controller.snapshot().phase).toBe("ready");
    expect(controller.snapshot().error).toBe("Model gagal.");
    await controller.scan("dikenali");
    expect(controller.snapshot().phase).toBe("idle");
    expect(controller.snapshot().session).toBeNull();
    expect(controller.snapshot().error).toBe("Sesi berakhir.");
  });

  test("kegagalan menutup sesi tetap menghentikan UI", async () => {
    const controller = new ScanController({ start: async () => session, scan: async () => pendingResult,
      stop: async () => { throw new ApiError(0, "Koneksi gagal."); } });
    await controller.start();
    await controller.stop();
    expect(controller.snapshot().phase).toBe("idle");
    expect(controller.snapshot().error).toContain("kedaluwarsa");
  });
});

test("tanggal dan jam mengikuti tengah malam WITA", () => {
  expect(witaDate(new Date("2026-12-26T15:59:59Z"))).toBe("2026-12-26");
  expect(witaDate(new Date("2026-12-26T16:00:00Z"))).toBe("2026-12-27");
  expect(formatWita("2026-12-26T16:00:00Z")).toMatch(/00[.:]00[.:]00/);
});

