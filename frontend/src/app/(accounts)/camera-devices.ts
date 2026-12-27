export type CameraOption = {
  deviceId: string;
  label: string;
  isRear: boolean;
};

export function isRearCameraLabel(label: string): boolean {
  return /\b(back|rear|environment|belakang)\b/i.test(label);
}

export async function listVideoCameras(): Promise<CameraOption[]> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.enumerateDevices) {
    return [];
  }
  const devices = await navigator.mediaDevices.enumerateDevices();
  const videos = devices.filter((d) => d.kind === "videoinput" && d.deviceId);
  return videos.map((d, index) => {
    const label = d.label.trim() || `Kamera ${index + 1}`;
    return {
      deviceId: d.deviceId,
      label,
      isRear: isRearCameraLabel(label),
    };
  });
}

export async function requestCameraList(): Promise<CameraOption[]> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    throw new Error("Browser ini tidak mendukung kamera. Gunakan localhost atau HTTPS.");
  }
  // Minta izin kamera singkat agar browser menampilkan nama perangkat kamera yang sebenarnya.
  const probe = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
  probe.getTracks().forEach((track) => track.stop());
  return listVideoCameras();
}

export async function openCameraStream(deviceId: string): Promise<MediaStream> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    throw new Error("Browser ini tidak mendukung kamera. Gunakan localhost atau HTTPS.");
  }
  if (!deviceId) {
    return navigator.mediaDevices.getUserMedia({ video: true, audio: false });
  }
  try {
    return await navigator.mediaDevices.getUserMedia({
      video: { deviceId: { exact: deviceId } },
      audio: false,
    });
  } catch (error) {
    if (error instanceof DOMException && (error.name === "OverconstrainedError" || error.name === "NotFoundError")) {
      return navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    }
    throw error;
  }
}
