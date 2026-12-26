export function AdminNav({ current }: { current: "students" | "attendance" | "history" }) {
  const links = [
    { key: "students", label: "Mahasiswa" },
    { key: "attendance", label: "Pemindaian" },
    { key: "history", label: "Riwayat" },
  ] as const;
  return <nav className="admin-nav" aria-label="Navigasi admin">
    {links.map(link => <a key={link.key} href={"/" + link.key} aria-current={current === link.key ? "page" : undefined}>
      {link.label}
    </a>)}
  </nav>;
}
