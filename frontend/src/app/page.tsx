import CameraStation from "./camera-station";
import { demoEnabled } from "./demo-mode";

export const dynamic = "force-dynamic";

export default function Home() {
  return <CameraStation demoEnabled={demoEnabled()} />;
}
