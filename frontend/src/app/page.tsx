import CameraStation from "./camera-station";
import KioskAttendance from "./kiosk-attendance";
import { demoEnabled } from "./demo-mode";
import { accountsEnabled, recognitionEnabled } from "./accounts-mode";

export const dynamic = "force-dynamic";

export default function Home() {
  if (recognitionEnabled()) {
    return <KioskAttendance demoEnabled={demoEnabled()} />;
  }
  return (
    <CameraStation
      demoEnabled={demoEnabled()}
      accountsEnabled={accountsEnabled()}
      recognitionEnabled={false}
    />
  );
}
