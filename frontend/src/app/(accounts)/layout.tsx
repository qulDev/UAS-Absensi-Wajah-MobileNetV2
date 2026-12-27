import { notFound } from "next/navigation";
import { accountsEnabled, mobileEnrollmentEnabled, recognitionEnabled } from "../accounts-mode";
import AccountNav from "./nav";
import "./accounts.css";

export const dynamic = "force-dynamic";

export default function AccountsLayout({ children }: { children: React.ReactNode }) {
  if (!accountsEnabled()) notFound();
  return (
    <main className="account-shell">
      <AccountNav recognition={recognitionEnabled()} mobileDemo={mobileEnrollmentEnabled()} />
      {children}
      <footer className="account-footer">
        <span>UAS Deep Learning · Kelompok 2 · Transfer Learning MobileNetV2</span>
        <span>Universitas Bumigora</span>
      </footer>
    </main>
  );
}
