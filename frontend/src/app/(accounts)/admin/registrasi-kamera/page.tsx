import { notFound } from "next/navigation";
import { recognitionEnabled } from "../../../accounts-mode";
import LiveEnroll from "./live-enroll";

export const dynamic = "force-dynamic";

export default function LiveEnrollPage() {
  if (!recognitionEnabled()) notFound();
  return <LiveEnroll />;
}
