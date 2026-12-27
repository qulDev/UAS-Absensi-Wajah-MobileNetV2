import { AccountError } from "./client";

export type ProfileItem = {
  student_id: number;
  nim: string;
  name: string;
  has_profile: boolean;
  compatible: boolean;
  sample_count: number;
  updated_at: string | null;
};

export type ProfileList = {
  items: ProfileItem[];
  has_more: boolean;
  pipeline_version: string;
};

export type EnrollSession = {
  session_id: string;
  student_id: number;
  name: string;
  nim: string;
  count: number;
  target: number;
  pose: string | null;
  expires_in: number;
};

export type EnrollFrameResult = {
  accepted: boolean;
  completed: boolean;
  status: string;
  message: string;
  count: number;
  target: number;
  pose: string | null;
};

export type ScanSession = {
  session_id: string;
  expires_in: number;
  profile_count: number;
  stable_frames: number;
  threshold: number;
  detector: string;
  ready: boolean;
};

export const scanStatusLabels = {
  hadir: "Hadir",
  sudah_absen: "Sudah absen",
  tidak_dikenali: "Tidak dikenali",
  tanpa_wajah: "Tidak ada wajah",
  banyak_wajah: "Lebih dari satu wajah",
  belum_stabil: "Memverifikasi wajah",
} as const;

export type ScanStatus = keyof typeof scanStatusLabels;

// null = hasil akhir; jangan jadwalkan frame berikutnya.
export function nextScanDelay(status: ScanStatus): number | null {
  if (status === "hadir" || status === "sudah_absen") return null;
  return status === "belum_stabil" ? 400 : 1000;
}

export type ScanResult = {
  status: ScanStatus;
  message: string;
  streak: number;
  required: number;
  score: number | null;
  name?: string;
  nim?: string;
  recorded_at?: string;
};

const uuidRe = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const witaClock = new Intl.DateTimeFormat("id-ID", {
  timeZone: "Asia/Makassar",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hourCycle: "h23",
});

export function formatWitaClock(iso: string): string {
  return witaClock.format(new Date(iso)) + " WITA";
}

export function explainCameraError(error: unknown): string {
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError" || error.name === "SecurityError") {
      return "Izin kamera ditolak. Izinkan kamera di pengaturan browser, lalu coba lagi.";
    }
    if (error.name === "NotFoundError") {
      return "Kamera tidak ditemukan. Sambungkan kamera, lalu coba lagi.";
    }
    if (error.name === "NotReadableError") {
      return "Kamera sedang dipakai aplikasi lain. Tutup aplikasi tersebut, lalu coba lagi.";
    }
    if (error.name === "OverconstrainedError") {
      return "Kamera yang dipilih tidak tersedia pada perangkat ini. Pilih kamera lain, lalu coba lagi.";
    }
  }
  return "Kamera gagal dibuka. Pastikan akses melalui localhost atau HTTPS, lalu coba lagi.";
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

export type RecognitionStatus = {
  enabled: boolean;
  ready: boolean;
  detector: string;
  threshold: number;
  stable_frames: number;
  enroll_target: number;
  pipeline_version: string;
  enrolled_count: number;
};

export function isRecognitionStatus(v: unknown): v is RecognitionStatus {
  if (!isRecord(v)) return false;
  return (
    typeof v.enabled === "boolean" &&
    typeof v.ready === "boolean" &&
    typeof v.detector === "string" &&
    typeof v.threshold === "number" &&
    typeof v.stable_frames === "number" &&
    typeof v.enroll_target === "number" &&
    typeof v.pipeline_version === "string" &&
    typeof v.enrolled_count === "number"
  );
}

export function isProfileList(v: unknown): v is ProfileList {
  if (!isRecord(v) || typeof v.has_more !== "boolean" || typeof v.pipeline_version !== "string" || !Array.isArray(v.items)) {
    return false;
  }
  return v.items.every((item: unknown) => {
    if (!isRecord(item)) return false;
    return (
      typeof item.student_id === "number" &&
      typeof item.nim === "string" &&
      typeof item.name === "string" &&
      typeof item.has_profile === "boolean" &&
      typeof item.compatible === "boolean" &&
      typeof item.sample_count === "number" &&
      (item.updated_at === null || typeof item.updated_at === "string")
    );
  });
}

export function isEnrollSession(v: unknown): v is EnrollSession {
  if (!isRecord(v)) return false;
  return (
    typeof v.session_id === "string" &&
    uuidRe.test(v.session_id) &&
    typeof v.student_id === "number" &&
    typeof v.name === "string" &&
    typeof v.nim === "string" &&
    typeof v.count === "number" &&
    typeof v.target === "number" &&
    (v.pose === null || typeof v.pose === "string") &&
    typeof v.expires_in === "number"
  );
}

export function isEnrollFrameResult(v: unknown): v is EnrollFrameResult {
  if (!isRecord(v)) return false;
  return (
    typeof v.accepted === "boolean" &&
    typeof v.completed === "boolean" &&
    typeof v.status === "string" &&
    typeof v.message === "string" &&
    typeof v.count === "number" &&
    typeof v.target === "number" &&
    (v.pose === null || typeof v.pose === "string")
  );
}

export function isScanSession(v: unknown): v is ScanSession {
  if (!isRecord(v)) return false;
  return (
    typeof v.session_id === "string" &&
    uuidRe.test(v.session_id) &&
    typeof v.expires_in === "number" &&
    typeof v.profile_count === "number" &&
    typeof v.stable_frames === "number" &&
    typeof v.threshold === "number" &&
    typeof v.detector === "string" &&
    typeof v.ready === "boolean"
  );
}

export function isScanResult(v: unknown): v is ScanResult {
  if (!isRecord(v)) return false;
  if (
    typeof v.status !== "string" ||
    !Object.hasOwn(scanStatusLabels, v.status) ||
    typeof v.message !== "string" ||
    typeof v.streak !== "number" ||
    typeof v.required !== "number" ||
    (v.score !== null && typeof v.score !== "number")
  ) {
    return false;
  }
  if (v.status === "hadir" || v.status === "sudah_absen") {
    return (
      typeof v.name === "string" &&
      typeof v.nim === "string" &&
      typeof v.recorded_at === "string" &&
      Number.isFinite(Date.parse(v.recorded_at))
    );
  }
  return true;
}

const errorMap: Record<number, string> = {
  401: "Sesi berakhir. Silakan masuk kembali.",
  403: "Akses admin diperlukan.",
  404: "Sesi tidak berlaku atau sudah berakhir. Mulai sesi baru.",
  409: "Permintaan sebelumnya masih diproses. Tunggu sebentar.",
  413: "Ukuran gambar terlalu besar (maksimal 2 MiB).",
  415: "Format gambar tidak didukung.",
  422: "Gambar tidak valid. Coba ambil ulang.",
  429: "Terlalu banyak permintaan. Tunggu sebentar.",
  503: "Model pengenalan belum siap di server. Periksa bobot model atau coba sebentar lagi.",
};

export async function sendFrameRequest(path: string, blob: Blob, signal?: AbortSignal): Promise<unknown> {
  const timeout = AbortSignal.timeout(45_000);
  const response = await fetch("/api/v1/" + path, {
    method: "POST",
    headers: { "X-UAS-Action": "1", "Content-Type": blob.type || "image/jpeg" },
    body: blob,
    credentials: "same-origin",
    cache: "no-store",
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  }).catch(() => {
    throw new AccountError(0, "Koneksi ke server terputus. Coba lagi.");
  });
  if (!response.ok) {
    throw new AccountError(response.status, errorMap[response.status] ?? "Permintaan gagal. Coba lagi.");
  }
  return response.json().catch(() => {
    throw new AccountError(502, "Respons server tidak valid.");
  });
}

export async function deleteAccountResource(path: string, keepalive = false): Promise<void> {
  const response = await fetch("/api/v1/" + path, {
    method: "DELETE",
    headers: { "X-UAS-Action": "1" },
    credentials: "same-origin",
    cache: "no-store",
    keepalive,
  }).catch(() => {
    throw new AccountError(0, "Koneksi gagal. Coba lagi.");
  });
  if (!response.ok && response.status !== 404) {
    throw new AccountError(response.status, errorMap[response.status] ?? "Gagal menghapus data.");
  }
}

export async function captureFrameBlob(
  video: HTMLVideoElement,
  maxSide = 640,
  quality = 0.82,
): Promise<Blob> {
  const vw = video.videoWidth;
  const vh = video.videoHeight;
  if (!vw || !vh) {
    throw new Error("Kamera belum siap menampilkan gambar.");
  }
  const scale = Math.min(1, maxSide / Math.max(vw, vh));
  const width = Math.max(1, Math.round(vw * scale));
  const height = Math.max(1, Math.round(vh * scale));
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Kanvas browser tidak tersedia.");
  ctx.drawImage(video, 0, 0, width, height);
  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (!blob) reject(new Error("Gagal mengambil frame dari kamera."));
        else resolve(blob);
      },
      "image/jpeg",
      quality,
    );
  });
}
