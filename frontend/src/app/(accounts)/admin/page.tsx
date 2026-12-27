import Dashboard from "../dashboard";
import { mobileEnrollmentEnabled, recognitionEnabled } from "../../accounts-mode";
export default function AdminPage() {
  return <Dashboard role="admin" mobileDemo={mobileEnrollmentEnabled()} recognition={recognitionEnabled()} />;
}
