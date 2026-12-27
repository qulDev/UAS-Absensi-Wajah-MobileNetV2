import { notFound } from "next/navigation";
import { recognitionEnabled } from "../../../accounts-mode";
import LiveAttendance from "./live-attendance";

export const dynamic = "force-dynamic";

export default function LiveAttendancePage() {
  if (!recognitionEnabled()) notFound();
  return <LiveAttendance />;
}
