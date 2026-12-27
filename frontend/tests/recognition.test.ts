import { describe, expect, test } from "bun:test";
import { recognitionEnabled } from "../src/app/accounts-mode";
import { isRearCameraLabel } from "../src/app/(accounts)/camera-devices";
import {
  explainCameraError,
  formatWitaClock,
  isEnrollFrameResult,
  isEnrollSession,
  isProfileList,
  isRecognitionStatus,
  isScanResult,
  isScanSession,
  nextScanDelay,
} from "../src/app/(accounts)/recognition-client";

describe("recognition feature gate and validators", () => {
  test("hasil akhir menghentikan pemindaian; hasil sementara tetap dipindai", () => {
    expect(nextScanDelay("hadir")).toBeNull();
    expect(nextScanDelay("sudah_absen")).toBeNull();
    expect(nextScanDelay("belum_stabil")).toBe(400);
    expect(nextScanDelay("tanpa_wajah")).toBe(1000);
    expect(nextScanDelay("banyak_wajah")).toBe(1000);
    expect(nextScanDelay("tidak_dikenali")).toBe(1000);
  });
  test("recognitionEnabled requires ACCOUNTS_ENABLED=1 and RECOGNITION_ENABLED=1 on local and server", () => {
    const prevAcc = process.env.ACCOUNTS_ENABLED;
    const prevRec = process.env.RECOGNITION_ENABLED;
    const prevEnv = process.env.APP_ENV;
    try {
      process.env.ACCOUNTS_ENABLED = "1";
      process.env.RECOGNITION_ENABLED = "1";
      process.env.APP_ENV = "server";
      expect(recognitionEnabled()).toBe(true);

      process.env.RECOGNITION_ENABLED = "0";
      expect(recognitionEnabled()).toBe(false);

      process.env.ACCOUNTS_ENABLED = "0";
      process.env.RECOGNITION_ENABLED = "1";
      expect(recognitionEnabled()).toBe(false);
    } finally {
      process.env.ACCOUNTS_ENABLED = prevAcc;
      process.env.RECOGNITION_ENABLED = prevRec;
      process.env.APP_ENV = prevEnv;
    }
  });

  test("validates profile list, enroll session, and frame responses", () => {
    expect(
      isProfileList({
        items: [
          {
            student_id: 1,
            nim: "220101",
            name: "Andrian",
            has_profile: true,
            compatible: true,
            sample_count: 12,
            updated_at: "2026-12-27T12:00:00Z",
          },
        ],
        has_more: false,
        pipeline_version: "r1-dense512-session-centroid-cosine-v1|det=haar|tf=2.22.0|keras=3.15.1",
      }),
    ).toBe(true);

    expect(
      isEnrollSession({
        session_id: "11111111-1111-4111-8111-111111111111",
        student_id: 1,
        name: "Andrian",
        nim: "220101",
        count: 0,
        target: 12,
        pose: "Hadap depan",
        expires_in: 600,
      }),
    ).toBe(true);

    expect(
      isEnrollFrameResult({
        accepted: true,
        completed: false,
        status: "diterima",
        message: "Sampel 1/12 diterima.",
        count: 1,
        target: 12,
        pose: "Hadap depan",
      }),
    ).toBe(true);
  });

  test("validates scan session, hadir, and rejection responses", () => {
    expect(
      isScanSession({
        session_id: "22222222-2222-4222-8222-222222222222",
        expires_in: 900,
        profile_count: 4,
        stable_frames: 3,
        threshold: 0.8,
        detector: "haar",
        ready: true,
      }),
    ).toBe(true);

    expect(
      isScanResult({
        status: "hadir",
        message: "Kehadiran berhasil dicatat.",
        name: "M. Rizqullah",
        nim: "220102",
        recorded_at: "2026-12-27T04:00:00Z",
        streak: 3,
        required: 3,
        score: 0.9123,
      }),
    ).toBe(true);

    expect(
      isScanResult({
        status: "hadir",
        message: "Tanpa identitas harus ditolak validator.",
        streak: 3,
        required: 3,
        score: 0.9,
      }),
    ).toBe(false);

    expect(
      isScanResult({
        status: "tidak_dikenali",
        message: "Wajah tidak dikenali.",
        streak: 0,
        required: 3,
        score: 0.612,
      }),
    ).toBe(true);

    expect(formatWitaClock("2026-12-27T04:00:00Z")).toContain("12");
    expect(explainCameraError(new DOMException("denied", "NotAllowedError"))).toContain("ditolak");
    expect(explainCameraError(new DOMException("bad", "OverconstrainedError"))).toContain("tidak tersedia");
    expect(isRearCameraLabel("Camera2 0, facing back")).toBe(true);
    expect(isRearCameraLabel("Kamera belakang")).toBe(true);
    expect(isRearCameraLabel("Integrated Webcam")).toBe(false);
    expect(
      isRecognitionStatus({
        enabled: true,
        ready: true,
        detector: "haar",
        threshold: 0.8,
        stable_frames: 3,
        enroll_target: 12,
        pipeline_version: "v1",
        enrolled_count: 2,
      }),
    ).toBe(true);
  });
});
