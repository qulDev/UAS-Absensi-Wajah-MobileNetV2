import { recognitionEnabled } from "../../../accounts-mode";
import StudentsManager from "./students-manager";

export const dynamic = "force-dynamic";

export default function StudentsPage() {
  return <StudentsManager recognition={recognitionEnabled()} />;
}
