import { expect, spyOn, test } from "bun:test";
import { accountRequest, homeFor, isAccount, isDashboard, validToken, witaDate, isAccountHistory, buildAttendanceCsv } from "../src/app/(accounts)/client";
import { accountsEnabled } from "../src/app/accounts-mode";

const admin = { role: "admin", username: "operator", student_id: null, name: null, nim: null };
const student = { role: "student", username: null, student_id: 1, name: "Contoh", nim: "TEST-1" };

test("peran dari API menentukan tujuan dashboard", () => {
  expect(homeFor("admin")).toBe("/admin");
  expect(homeFor("student")).toBe("/mahasiswa");
  expect(isAccount(admin)).toBe(true);
  expect(isAccount(student)).toBe(true);
  expect(isAccount({role: "admin", student_id: 5})).toBe(false);
});
test("ringkasan hanya menerima kontrak valid", () => {
  const data = {account: admin, date: "2026-12-27", students: 3, active: 1, pending: 2, present: 0};
  expect(isDashboard(data)).toBe(true);
  expect(isDashboard({...data, active: -1})).toBe(false);
  expect(isDashboard({account: student, date: data.date, recorded_at: null})).toBe(true);
  expect(isDashboard({account: student, date: data.date, recorded_at: "invalid"})).toBe(false);
  expect(isDashboard({account: student, date: data.date, recorded_at: null, students: 3})).toBe(false);
});
test("token aktivasi harus sesuai format", () => {
  expect(validToken("A".repeat(43))).toBe(true);
  expect(validToken("A".repeat(42))).toBe(false);
  expect(validToken("A".repeat(42)+"?")).toBe(false);
});
test("hapus mahasiswa mengirim DELETE berdasarkan ID dengan header aksi", async () => {
  const request = spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), {status: 200}));
  try {
    expect(await accountRequest("admin/students/7", undefined, undefined, "DELETE")).toEqual({ok: true});
    expect(request).toHaveBeenCalledTimes(1);
    const [path, init] = request.mock.calls[0];
    expect(path).toBe("/api/v1/admin/students/7");
    expect(init?.method).toBe("DELETE");
    expect(new Headers(init?.headers).get("X-UAS-Action")).toBe("1");
    expect(init?.credentials).toBe("same-origin");
    expect(init?.body).toBeUndefined();
  } finally {
    request.mockRestore();
  }
});
test("fitur akun memerlukan opt-in", () => {
  const previous = process.env.ACCOUNTS_ENABLED;
  try {
    delete process.env.ACCOUNTS_ENABLED;
    expect(accountsEnabled()).toBe(false);
    process.env.ACCOUNTS_ENABLED = "1";
    expect(accountsEnabled()).toBe(true);
  } finally {
    if (previous === undefined) delete process.env.ACCOUNTS_ENABLED;
    else process.env.ACCOUNTS_ENABLED = previous;
  }
});

test("tanggal riwayat mengikuti batas tengah malam WITA", () => {
  expect(witaDate(new Date("2026-12-26T15:59:59Z"))).toBe("2026-12-26");
  expect(witaDate(new Date("2026-12-26T16:00:00Z"))).toBe("2026-12-27");
});
test("kontrak riwayat memisahkan admin, mahasiswa dan hari kosong", () => {
  const date = "2026-12-27";
  const entry = {recorded_at:"2026-12-26T16:00:00Z"};
  const personal = {date,items:[entry]};
  const admin = {date,items:[{...entry,attendance_id:"1",name:"Contoh",nim:"TEST-1"}],has_more:false};
  expect(isAccountHistory(personal,"student",date)).toBe(true);
  expect(isAccountHistory(admin,"admin",date)).toBe(true);
  expect(isAccountHistory(admin,"student",date)).toBe(false);
  expect(isAccountHistory(personal,"admin",date)).toBe(false);
  expect(isAccountHistory({...personal,items:[{...entry,nim:"TEST-2"}]},"student",date)).toBe(false);
  expect(isAccountHistory({...personal,items:[{recorded_at:"2026-12-27T16:00:00Z"}]},"student",date)).toBe(false);
  expect(isAccountHistory({...personal,items:[{recorded_at:"2026-12-27T01:00:00"}]},"student",date)).toBe(false);
  expect(isAccountHistory({...personal,items:[]},"student",date)).toBe(true);
  expect(isAccountHistory({...admin,items:[]},"admin",date)).toBe(true);
  expect(isAccountHistory({...admin,items:[{...entry,attendance_id:"1",name:"Contoh",nim:"TEST-1",confidence:0.9123}]},"admin",date)).toBe(true);
  expect(isAccountHistory({...admin,items:[{...entry,name:"Contoh",nim:"TEST-1"}]},"admin",date)).toBe(false);
  expect(isAccountHistory({...admin,items:[{...admin.items[0],attendance_id:"0"}]},"admin",date)).toBe(false);
  expect(isAccountHistory({...personal,items:[{...entry,attendance_id:"1"}]},"student",date)).toBe(false);
});

test("ekspor CSV memformat waktu WITA, skor cosine, dan menetralkan formula", () => {
  const csv = buildAttendanceCsv("2026-12-27", [
    { attendance_id: "1", name: "=CMD()", nim: "220101", recorded_at: "2026-12-27T04:00:00Z", confidence: 0.91234 },
  ]);
  expect(csv).toContain('"No","Tanggal WITA","NIM","Nama","Waktu WITA","Skor Cosine","Status"');
  expect(csv).toContain('"\'=CMD()"');
  expect(csv).toContain('"0.9123"');
  expect(csv).toContain("12");
});
