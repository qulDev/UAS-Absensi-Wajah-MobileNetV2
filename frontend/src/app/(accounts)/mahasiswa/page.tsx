import Dashboard from "../dashboard";
import { mobileEnrollmentEnabled } from "../../accounts-mode";
export default function StudentPage() { return <Dashboard role="student" mobileDemo={mobileEnrollmentEnabled()}/>; }
