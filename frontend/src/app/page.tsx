"use client";

import { useState } from "react";

export default function Home() {
  const [status, setStatus] = useState("Belum diperiksa");
  const checking = status === "Memeriksa…";

  async function check() {
    setStatus("Memeriksa…");
    try {
      const res = await fetch("/api/ready", { signal: AbortSignal.timeout(5000) });
      if (res.status === 503) return setStatus("Database belum siap");
      if (!res.ok || (await res.json()).status !== "ok") throw Error();
      setStatus("API dan database terhubung");
    } catch {
      setStatus("API belum dapat dijangkau");
    }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-5xl flex-col justify-between px-6 py-10 sm:px-12">
      <header className="flex justify-between border-b border-current pb-4 font-mono text-sm">
        <span>UNIVERSITAS BUMIGORA</span><span>KELOMPOK 17</span>
      </header>
      <section className="py-16">
        <p className="mb-5 font-mono text-sm uppercase tracking-widest">UAS Deep Learning</p>
        <h1 className="text-6xl font-semibold leading-none tracking-tighter sm:text-8xl">Absensi wajah</h1>
        <p className="mt-6 max-w-md text-lg">Pengenalan wajah dengan MobileNetV2 masih dalam pengembangan. Kamera belum aktif.</p>
      </section>
      <footer className="flex flex-wrap items-center gap-5 border-t border-current pt-6">
        <button disabled={checking} onClick={check} className="cursor-pointer rounded-full bg-[#14392f] px-6 py-3 text-white hover:bg-[#265847] disabled:opacity-60">Periksa koneksi</button>
        <span role="status">{status}</span>
      </footer>
    </main>
  );
}
