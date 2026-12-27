import { notFound } from "next/navigation";
import { mobileEnrollmentEnabled } from "../../../accounts-mode";
import AdminEnrollment from "./admin-enrollment";

export default function Page() {
  if (!mobileEnrollmentEnabled()) notFound();
  return <AdminEnrollment />;
}
