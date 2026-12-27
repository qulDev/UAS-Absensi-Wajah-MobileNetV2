"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  CalendarCheck2,
  Camera,
  LayoutDashboard,
  LogOut,
  ScanFace,
  UserCheck,
  Users,
} from "lucide-react";
import { accountRequest } from "./client";

type Props = {
  recognition: boolean;
  mobileDemo: boolean;
};

export default function AccountNav({ recognition, mobileDemo }: Props) {
  const pathname = usePathname() || "";
  const [leaving, setLeaving] = useState(false);

  const isAdmin = pathname.startsWith("/admin");
  const isStudent = pathname.startsWith("/mahasiswa");
  const brandHref = isAdmin ? "/admin" : isStudent ? "/mahasiswa" : "/";

  const adminLinks = [
    { href: "/admin", label: "Dashboard", icon: LayoutDashboard, exact: true },
    ...(recognition
      ? [
          { href: "/admin/absensi", label: "Absensi live", icon: UserCheck, exact: false },
          { href: "/admin/registrasi-kamera", label: "Registrasi wajah", icon: Camera, exact: false },
        ]
      : []),
    { href: "/admin/mahasiswa", label: "Mahasiswa", icon: Users, exact: false },
    { href: "/admin/riwayat", label: "Riwayat", icon: CalendarCheck2, exact: false },
    ...(mobileDemo && !recognition
      ? [{ href: "/admin/registrasi-wajah", label: "Registrasi contoh", icon: Camera, exact: false }]
      : []),
  ];

  const studentLinks = [
    { href: "/mahasiswa", label: "Dashboard", icon: LayoutDashboard, exact: true },
    { href: "/mahasiswa/riwayat", label: "Riwayat saya", icon: CalendarCheck2, exact: false },
    ...(mobileDemo
      ? [{ href: "/mahasiswa/registrasi-wajah", label: "Registrasi contoh", icon: Camera, exact: false }]
      : []),
  ];

  const links = isAdmin ? adminLinks : isStudent ? studentLinks : [];

  async function logout() {
    if (leaving) return;
    setLeaving(true);
    try {
      await accountRequest("auth/logout", {});
    } catch {
      // Tetap arahkan ke halaman masuk bila sesi sudah berakhir.
    } finally {
      window.location.replace("/masuk");
    }
  }

  return (
    <header className="account-topbar">
      <div className="account-topbar-row">
        <Link href={brandHref} className="account-brand">
          <ScanFace size={26} aria-hidden="true" />
          <span>Universitas Bumigora</span>
          <span className="account-role-pill">
            {isAdmin ? "Admin" : isStudent ? "Mahasiswa" : "Portal Absensi"}
          </span>
        </Link>

        {links.length > 0 ? (
          <button
            type="button"
            className="account-logout-btn"
            disabled={leaving}
            onClick={() => void logout()}
          >
            <LogOut size={16} aria-hidden="true" />
            {leaving ? "Keluar…" : "Keluar"}
          </button>
        ) : (
          <Link href="/" className="account-back-home">
            ← Absensi wajah
          </Link>
        )}
      </div>

      {links.length > 0 && (
        <nav className="account-nav" aria-label={isAdmin ? "Navigasi admin" : "Navigasi mahasiswa"}>
          {links.map((item) => {
            const active = item.exact
              ? pathname === item.href
              : pathname === item.href || pathname.startsWith(item.href + "/");
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={active ? "account-nav-link active" : "account-nav-link"}
              >
                <Icon size={16} aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
}
