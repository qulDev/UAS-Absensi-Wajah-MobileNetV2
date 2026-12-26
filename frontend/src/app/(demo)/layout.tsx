import { ScanFace } from "lucide-react";
import { notFound } from "next/navigation";
import { demoEnabled } from "../demo-mode";
import "./demo.css";

export const dynamic = "force-dynamic";
export const metadata = { title: "Absensi wajah | Universitas Bumigora", referrer: "no-referrer" };

export default function DemoLayout({ children }: { children: React.ReactNode }) {
  if (!demoEnabled()) notFound();
  return (
    <main className="station demo">
      <header className="station-header">
        <a className="station-brand" href="/"><ScanFace aria-hidden size={28} /> Universitas Bumigora</a>
        <span>Absensi wajah · Simulasi lokal</span>
      </header>
      {children}
      <footer className="station-footer">
        <span>Kamera tetap mati. Simulasi tidak menyimpan wajah atau mencatat kehadiran riil.</span>
      </footer>
    </main>
  );
}
