"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Camera, CheckCircle2, ScanFace, ShieldCheck } from "lucide-react";
import { accountRequest, AccountError, errorMessage, validToken } from "../../client";
import { isEnrollment, openStates, states, type Enrollment } from "../../enrollment-client";

const base = "me/face-enrollment";
const outcomes = {
  ok: "Sampel baik", buram: "Buram", kosong: "Tidak ada wajah", ganda: "Lebih dari satu wajah",
} as const;
type Outcome = keyof typeof outcomes;
type Pending = { action: "sample" | "verify"; enrollment_id: string; request_id: string; result: string };

export default function StudentEnrollment() {
  const [data, setData] = useState<Enrollment | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [consent, setConsent] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>("ok");
  const [verifyResult, setVerifyResult] = useState<"ok" | "gagal">("ok");
  const [hasToken, setHasToken] = useState(false);
  const [retry, setRetry] = useState(false);
  const token = useRef("");
  const initialized = useRef(false);
  const request = useRef<AbortController | null>(null);
  const pending = useRef<Pending | null>(null);
  const working = useRef(false);

  const update = (value: unknown) => {
    if (!isEnrollment(value)) throw new Error("invalid response");
    setData(value); return value;
  };
  function handleError(cause: unknown, fallback?: string) {
    if (cause instanceof AccountError && cause.status === 401) {
      setData(null);
      setError("Silakan masuk sebagai mahasiswa, lalu buka kembali tautan undangan asli.");
      return;
    }
    if (cause instanceof AccountError && cause.status === 403) {
      setData(null);
      setError("Gunakan akun mahasiswa contoh yang aktif (NIM TEST-*).");
      return;
    }
    if (cause instanceof AccountError && cause.status === 409) {
      setError("Tahap registrasi berubah. Tekan Perbarui status.");
      return;
    }
    setError(fallback ?? errorMessage(cause));
  }
  const load = useCallback(async () => {
    if (working.current) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoading(true); setError("");
    try {
      const result = await accountRequest(base, undefined, controller.signal);
      if (!controller.signal.aborted) {
        if (!isEnrollment(result)) throw new Error();
        setData(result);
        if (pending.current && (pending.current.enrollment_id !== result.id || !openStates.includes(result.status))) {
          pending.current = null; setRetry(false);
        }
      }
    } catch (cause) {
      if (!controller.signal.aborted) handleError(cause);
    } finally { if (!controller.signal.aborted) setLoading(false); }
  }, []);

  useEffect(() => {
    if (!initialized.current) {
      initialized.current = true;
      const fragment = window.location.hash.slice(1);
      if (fragment) {
        token.current = validToken(fragment) ? fragment : "";
        setHasToken(!!token.current);
        window.history.replaceState(window.history.state, "", window.location.pathname);
      }
    }
    void load();
    const visible = () => { if (!document.hidden) void load(); };
    const interval = window.setInterval(visible, 30_000);
    document.addEventListener("visibilitychange", visible);
    return () => {request.current?.abort(); window.clearInterval(interval); document.removeEventListener("visibilitychange", visible);};
  }, [load]);

  async function mutate(action: string, body: object, sample?: Pending) {
    if (working.current) return;
    working.current = true; setBusy(true); setError(""); request.current?.abort();
    const controller = new AbortController(); request.current = controller;
    try {
      const result = await accountRequest(base + "/" + action, body, controller.signal);
      if (controller.signal.aborted) return;
      update(result);
      pending.current = null; setRetry(false);
      if (action === "redeem") { token.current = ""; setHasToken(false); }
      setOutcome("ok"); setVerifyResult("ok");
    } catch (cause) {
      if (controller.signal.aborted) return;
      const uncertain = !(cause instanceof AccountError) || [0, 502, 503].includes(cause.status);
      if (sample && uncertain) {
        pending.current = sample; setRetry(true);
        setError("Hasil pengiriman belum pasti. Tekan Perbarui status atau Kirim ulang; ID sampel tetap sama.");
      } else {
        pending.current = null; setRetry(false);
        const failed = cause instanceof AccountError && cause.status === 422 && action === "sample";
        handleError(cause, failed ? ({buram:"Tahan posisi dan ulangi sampel contoh.",kosong:"Posisikan wajah contoh di tengah.",ganda:"Gunakan satu wajah contoh.",ok:"Ulangi sampel."}[outcome]) : undefined);
      }
    } finally {working.current = false; if (!controller.signal.aborted) setBusy(false);}
  }

  function sendSample(action: Pending["action"], result: string) {
    if (!data?.id || working.current) return;
    const next = pending.current ?? {action, enrollment_id: data.id, request_id: crypto.randomUUID(), result};
    pending.current = next;
    const {action: route, ...body} = next;
    void mutate(route, body, next);
  }
  const active = data && openStates.includes(data.status);
  const capture = data?.status === "mengambil_sampel" || data?.status === "verifikasi";
  const disabled = busy || loading;
  return <section className="account-dashboard">
    <div><a className="account-back" href="/mahasiswa"><ArrowLeft size={16}/> Dashboard mahasiswa</a><h1>Registrasi wajah</h1>
      <p className="account-note">Simulasi lokal untuk akun TEST-*. Tidak ada foto, rekaman video, profil wajah aktif, atau absensi.</p></div>
    {loading && <p role="status">Memuat status registrasi...</p>}
    {error && <div role="alert" className="account-error">{error} {!data && <a href="/masuk" className="account-primary">Masuk</a>}</div>}
    {!data && !loading && <button onClick={() => void load()}>Coba lagi</button>}
    {data && <div className="enrollment-grid">
      <div className="enrollment-visual">
        <div className="viewfinder enrollment-guide">
          <div className="face-guide" aria-hidden="true"/><ScanFace size={48} strokeWidth={1.3} aria-hidden="true" className="camera-placeholder"/>
          <div className="camera-state"><span/> Kamera tiruan</div>
        </div>
        <div className="enrollment-progress">
          <div><strong>{states[data.status]}</strong><span>{data.count} / {data.target} sampel</span></div>
          <progress value={data.count} max={data.target} aria-label="Progres sampel"/>
          {active && data.expires_at && <p className="account-note">Berlaku sampai {new Intl.DateTimeFormat("id-ID",{timeZone:"Asia/Makassar",dateStyle:"medium",timeStyle:"short"}).format(new Date(data.expires_at))} WITA</p>}
        </div>
      </div>
      <div className="enrollment-controls">
        {data.status === "baru" || data.status === "diundang" ? <>
          <h2>Undangan dari admin</h2>
          <p>Buka tautan registrasi wajah yang dibuat khusus untuk akun contoh Anda. Undangan akun dan undangan wajah berbeda.</p>
          {hasToken && <button className="account-primary" disabled={disabled} onClick={() => void mutate("redeem",{token:token.current})}>Gunakan undangan</button>}
          {!hasToken && <p>Belum ada tautan di halaman ini. Minta admin mengirimkan tautan pribadi.</p>}
        </> : data.status === "menunggu_persetujuan" ? <>
          <ShieldCheck size={30} aria-hidden="true"/><h2>Persetujuan simulasi</h2>
          <p>Untuk latihan, server menyimpan status persetujuan, jumlah sampel contoh, dan keputusan admin. Kamera tidak digunakan. Anda dapat menolak atau membatalkan. Jika memerlukan bantuan, hubungi admin.</p>
          <label className="enrollment-check"><input type="checkbox" checked={consent} disabled={disabled} onChange={e=>setConsent(e.target.checked)}/> Saya bersedia mengikuti simulasi.</label>
          <button className="account-primary" disabled={disabled || !consent} onClick={()=>void mutate("consent",{enrollment_id:data.id,accepted:true,version:"mobile-demo-v1"})}>Mulai latihan</button>
          <button disabled={disabled} onClick={()=>void mutate("consent",{enrollment_id:data.id,accepted:false,version:"mobile-demo-v1"})}>Tolak persetujuan</button>
        </> : capture ? <>
          <h2>{data.status === "verifikasi" ? "Verifikasi tambahan" : data.pose}</h2>
          <p>{data.status === "verifikasi" ? "Uji hasil verifikasi contoh. Kesempatan tersisa: " + data.remaining : "Simulasikan satu pengambilan manual. Setiap empat sampel berhasil, panduan posisi berubah."}</p>
          {data.status === "mengambil_sampel" ? <label className="enrollment-select">Kondisi contoh
            <select value={outcome} disabled={disabled || retry} onChange={e=>setOutcome(e.target.value as Outcome)}>
              {Object.entries(outcomes).map(([value,label])=><option key={value} value={value}>{label}</option>)}
            </select></label> : <label className="enrollment-select">Hasil contoh
            <select value={verifyResult} disabled={disabled || retry} onChange={e=>setVerifyResult(e.target.value as "ok"|"gagal")}><option value="ok">Cocok (simulasi)</option><option value="gagal">Gagal (simulasi)</option></select>
          </label>}
          <button className="account-primary" disabled={disabled} onClick={()=>sendSample(data.status==="verifikasi"?"verify":"sample",data.status==="verifikasi"?verifyResult:outcome)}>
            <Camera size={18}/>{busy?"Mengirim...":retry?"Kirim ulang":data.status==="verifikasi"?"Verifikasi contoh":"Ambil sampel contoh"}
          </button>
        </> : data.status === "menunggu_admin" ? <><h2>Menunggu tinjauan admin</h2><p>Pengambilan dan verifikasi contoh selesai. Admin perlu meninjau hasil simulasi.</p></> :
          data.status === "disetujui_demo" ? <><CheckCircle2 size={34}/><h2>Simulasi selesai</h2><p>Admin menyetujui latihan. Profil wajah dan absensi nyata tetap belum aktif.</p></> :
          <><h2>{states[data.status]}</h2><p>Minta undangan baru dari admin jika ingin mencoba kembali.</p></>}
        {retry && !capture && <button disabled={disabled} onClick={()=>sendSample("verify","ok")}>Kirim ulang tindakan</button>}
        {active && data.status !== "diundang" && <button disabled={disabled} onClick={()=>void mutate("cancel",{enrollment_id:data.id})}>Batalkan registrasi</button>}
        <button disabled={disabled} onClick={()=>void load()}>Perbarui status</button>
        <div className="account-notice"><h2>Uji kamera HP</h2><p>Pratinjau fisik terpisah, tanpa unggahan atau penyimpanan.</p><a className="account-back" href="/">Buka pratinjau kamera</a></div>
      </div>
    </div>}
  </section>;
}
