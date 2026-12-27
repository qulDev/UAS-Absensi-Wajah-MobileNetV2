"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Copy, RefreshCw } from "lucide-react";
import { accountRequest, AccountError, errorMessage } from "../../client";
import { invitationLink, isEnrollment, isReviewList, openStates, states, type ReviewRow } from "../../enrollment-client";

const base = "admin/face-enrollments";
export default function AdminEnrollment() {
  const [rows, setRows] = useState<ReviewRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [invite, setInvite] = useState("");
  const [copied, setCopied] = useState(false);
  const [checked, setChecked] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);
  const working = useRef(false);
  const load = useCallback(async () => {
    if (working.current) return;
    request.current?.abort();
    const controller = new AbortController(); request.current = controller;
    setLoading(true); setError(""); setRows([]); setChecked(null);
    try {
      const result = await accountRequest(base+"?"+new URLSearchParams({q:search,offset:String(offset)}),undefined,controller.signal);
      if (controller.signal.aborted) return;
      if (!isReviewList(result)) throw new Error();
      setRows(result.items); setHasMore(result.has_more);
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause));
    } finally {if (!controller.signal.aborted) setLoading(false);}
  },[search,offset]);
  useEffect(()=>{
    void load();
    const visible=()=>{if (!document.hidden) void load();};
    document.addEventListener("visibilitychange",visible);
    return ()=>{request.current?.abort();document.removeEventListener("visibilitychange",visible);};
  },[load]);

  async function act(row: ReviewRow, decision?: "setujui" | "tolak" | "batalkan") {
    if (working.current) return;
    working.current=true; setBusy(true); setError("");setInvite("");setCopied(false);
    const controller=new AbortController();request.current?.abort();request.current=controller;
    try {
      const result=await accountRequest(base+"/"+row.account_id+"/"+(decision?"decision":"invite"),
        decision?{enrollment_id:row.id,decision,checked:checked===row.id}:{},controller.signal);
      if (controller.signal.aborted) return;
      if (decision) {if (!isEnrollment(result)) throw new Error();}
      else {
        const link=invitationLink(result);
        if (!link) throw new Error();
        setInvite(window.location.origin+link);
      }
      working.current=false; await load();
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof AccountError && cause.status===409?"Status sudah berubah. Perbarui daftar.":errorMessage(cause));
    } finally {working.current=false;setBusy(false);}
  }
  const disabled=busy||loading;
  return <section className="account-dashboard">
    <div><a className="account-back" href="/admin"><ArrowLeft size={16}/> Dashboard admin</a><h1>Registrasi wajah mahasiswa</h1>
      <p className="account-note">Simulasi lokal. Hanya akun aktif dengan NIM berawalan TEST- yang muncul. Gunakan identitas rekaan.</p></div>
    <form className="student-search" onSubmit={e=>{e.preventDefault();setOffset(0);if(search===query && offset===0)void load();else setSearch(query);}}>
      <label>Cari mahasiswa contoh<input value={query} onChange={e=>setQuery(e.target.value)} maxLength={120} disabled={busy} placeholder="Nama contoh atau NIM TEST-"/></label>
      <button className="account-primary" disabled={disabled}>Cari</button><button type="button" disabled={disabled} onClick={()=>void load()}><RefreshCw size={16}/> Perbarui</button>
    </form>
    {invite && <div className="student-invite account-notice"><h2>Undangan wajah dibuat</h2><p>Berikan tautan ini hanya kepada pemilik akun contoh. Berlaku 24 jam, sekali pakai. Setelah keluar dari halaman, tautan tidak ditampilkan kembali.</p>
      <input readOnly value={invite} aria-label="Tautan undangan wajah" onFocus={e=>e.currentTarget.select()}/>
      <div className="student-actions"><button onClick={async()=>{try{await navigator.clipboard.writeText(invite);setCopied(true);}catch{setError("Salin tautan secara manual.");}}}><Copy size={16}/>{copied?"Tersalin":"Salin tautan"}</button><button onClick={()=>{setInvite("");setCopied(false);}}>Tutup</button></div>
    </div>}
    {error && <p role="alert" className="account-error">{error}</p>}
    {loading ? <p role="status">Memuat daftar...</p> : rows.length===0 && !error ? <div className="account-notice"><h2>Belum ada akun contoh aktif</h2><p>Buat mahasiswa TEST-*, aktifkan akunnya, kemudian kembali ke halaman ini.</p><a className="account-primary" href="/admin/mahasiswa">Kelola mahasiswa</a></div> :
      <div className="student-table-wrap"><table className="student-table"><thead><tr><th>Mahasiswa contoh</th><th>Status registrasi</th><th>Tindakan</th></tr></thead><tbody>
        {rows.map(row=><tr key={row.account_id}><td><strong>{row.name}</strong><span>{row.nim}</span></td><td>{states[row.status]}{row.status==="menunggu_admin"&&<span>{row.count} sampel contoh</span>}</td>
          <td><div className="student-actions">
            {!openStates.includes(row.status) && <button className="account-primary" disabled={disabled} onClick={()=>void act(row)}>Buat undangan</button>}
            {row.status==="menunggu_admin" && <><label className="enrollment-check"><input type="checkbox" checked={checked===row.id} disabled={disabled} onChange={e=>setChecked(e.target.checked?row.id:null)}/> Saya sudah meninjau simulasi</label>
              <button className="account-primary" disabled={disabled||checked!==row.id} onClick={()=>void act(row,"setujui")}>Setujui simulasi</button><button disabled={disabled} onClick={()=>void act(row,"tolak")}>Tolak</button></>}
            {openStates.includes(row.status) && row.status!=="menunggu_admin" && <button disabled={disabled} onClick={()=>void act(row,"batalkan")}>Batalkan</button>}
          </div></td></tr>)}
      </tbody></table></div>}
    <div className="student-actions"><button disabled={disabled||offset===0} onClick={()=>setOffset(Math.max(0,offset-25))}>Sebelumnya</button><button disabled={disabled||!hasMore} onClick={()=>setOffset(offset+25)}>Berikutnya</button></div>
  </section>;
}
