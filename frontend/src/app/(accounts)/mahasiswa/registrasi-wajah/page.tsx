import { notFound } from "next/navigation";
import { mobileEnrollmentEnabled } from "../../../accounts-mode";
import StudentEnrollment from "./student-enrollment";

export default function Page() {
  if (!mobileEnrollmentEnabled()) notFound();
  return <StudentEnrollment />;
}
