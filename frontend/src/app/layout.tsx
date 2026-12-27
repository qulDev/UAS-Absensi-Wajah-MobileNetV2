import "./globals.css";

export const metadata = { title: "Absensi · Kelompok 2" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="id"><body>{children}</body></html>;
}
