export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T>(path: string, body?: object, method = body ? "POST" : "GET", id = ""): Promise<T> {
  let res: Response;
  try {
    res = await fetch("/api/" + path, {
      method, cache: "no-store", signal: AbortSignal.timeout(8000),
      headers: { "Content-Type": "application/json", "X-Demo-Action": "1", "X-Enrollment": id },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Koneksi terputus. Periksa kembali status sebelum melanjutkan.");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok || !data) {
    throw new ApiError(res.status, typeof data?.detail === "string" ? data.detail : "API simulasi belum tersedia.");
  }
  return data;
}
