"""Uji integrasi HTTP lokal pada build Next.js dan API memori yang terisolasi."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import uuid

import httpx

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
NEXT = ["node", "node_modules/next/dist/bin/next"]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def service(command, cwd, env, url):
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    try:
        with httpx.Client(trust_env=False, timeout=2) as client:
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    if client.get(url).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError("Proses uji tidak siap di loopback.")
        yield
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def request(client, method, path, status=200, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code != status:
        raise AssertionError(f"{method}: HTTP {response.status_code}, diharapkan {status}.")
    return response


def keep_cookie(client, response):
    # httpx (bukan browser) tidak mengirim cookie Secure lewat HTTP localhost.
    # Gunakan secara eksplisit hanya dalam klien uji loopback yang terisolasi.
    cookies = response.headers.get_list("set-cookie")
    assert cookies and all("secure" in c.lower() and "httponly" in c.lower() for c in cookies)
    client.headers["Cookie"] = "; ".join(f"{key}={value}" for key, value in response.cookies.items())


def flow(base, password):
    with httpx.Client(base_url=base, trust_env=False, timeout=10, headers={"X-Demo-Action": "1"}) as admin, \
         httpx.Client(base_url=base, trust_env=False, timeout=10, headers={"X-Demo-Action": "1"}) as owner:
        assert request(admin, "GET", "/api/health").json() == {"status": "ok"}
        assert 'href="/login"' in request(admin, "GET", "/").text
        for path, label in (("/login", "Masuk sebagai admin"), ("/students", "Mahasiswa contoh"),
                            ("/register", "Undangan registrasi"), ("/attendance", "Pemindaian absensi"),
                            ("/history", "Riwayat")):
            assert label in request(admin, "GET", path).text
        request(admin, "GET", "/api/admin/enrollments", 401)
        keep_cookie(admin, request(admin, "POST", "/api/login", json={"password": password}))
        student = request(admin, "POST", "/api/admin/students", json={}).json()["student_id"]
        link = request(admin, "POST", "/api/enrollment-invitations", json={"student_id": student}).json()["link"]
        invited = request(owner, "POST", "/api/enrollments/redeem", json={"token": link.split("#", 1)[1]})
        keep_cookie(owner, invited)
        enrollment = invited.json()["id"]
        owner.headers["X-Enrollment"] = enrollment
        current = "/api/enrollments/current"
        assert request(owner, "POST", current + "/consent", json={"accepted": True, "version": "demo-v1"}).json()["status"] == "mengambil_sampel"
        request(owner, "POST", current + "/samples", 422, json={"request_id": str(uuid.uuid4()), "result": "buram"})
        assert request(owner, "GET", current).json()["count"] == 0
        for count in range(1, 21):
            sample = request(owner, "POST", current + "/samples", json={"request_id": str(uuid.uuid4()), "result": "ok"}).json()
            assert sample["count"] == count
        assert request(owner, "POST", current + "/verify", json={"result": "ok"}).json()["status"] == "menunggu_admin"
        assert request(admin, "GET", "/api/attendance").json()["items"] == []
        request(admin, "POST", f"/api/admin/enrollments/{enrollment}/decision", json={"student_id": student, "decision": "setujui", "checked": True})
        assert request(owner, "GET", current).json()["status"] == "disetujui_demo"
        print("Lulus: halaman lokal, akses operator, undangan, persetujuan dan 20 sampel sintetis.", flush=True)

        session = request(admin, "POST", "/api/attendance/sessions", json={}).json()["session_id"]
        def scan(scenario, status=200):
            frame = request(admin, "GET", "/api/attendance/demo-frames/" + scenario)
            assert frame.headers["content-type"] == "image/png"
            return request(admin, "POST", "/api/attendance/scan", status, content=frame.content, headers={
                "Content-Type": "image/png", "X-Scan-Session": session, "X-Frame-Id": str(uuid.uuid4()),
            }).json()
        for scenario, expected in (("asing", "tidak_dikenali"), ("kosong", "tanpa_wajah"), ("ganda", "banyak_wajah")):
            result = scan(scenario)
            assert result["simulation"] is True and result["status"] == expected and "name" not in result
        scan("model_gagal", 503)
        assert request(admin, "GET", "/api/attendance").json()["items"] == []
        for final in ("hadir", "sudah_absen"):
            assert [scan("dikenali")["status"] for _ in range(3)] == ["belum_stabil", "belum_stabil", final]
        history = request(admin, "GET", "/api/attendance").json()
        assert history["simulation"] is True and len(history["items"]) == 1
        request(admin, "DELETE", "/api/attendance/sessions/" + session)
        scan("dikenali", 401)
        request(admin, "DELETE", "/api/login")
        request(admin, "GET", "/api/attendance", 401)
        print("Lulus: penolakan, kestabilan, hadir, duplikasi, riwayat dan penghentian sesi.", flush=True)


def main():
    api_port, ui_port = free_port(), free_port()
    while ui_port == api_port:
        ui_port = free_port()
    password = secrets.token_urlsafe(24)
    api_url, ui_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{ui_port}"
    env = dict(os.environ, API_ORIGIN=api_url, NEXT_TELEMETRY_DISABLED="1")
    for key in ("DOCKER_BUILD", "DEMO_ADMIN_PASSWORD", "REGISTRATION_DEMO", "ACCOUNTS_ENABLED", "APP_ENV", "NODE_ENV"):
        env.pop(key, None)
    # Build dengan rewrite ke API uji; tidak menggunakan Nginx atau database aplikasi.
    subprocess.run(["bun", "run", "build"], cwd=FRONTEND, env=env, check=True)
    backend = [sys.executable, "-B", "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", str(api_port), "--no-access-log"]
    frontend = NEXT + ["start", "--hostname", "127.0.0.1", "--port", str(ui_port)]
    with service(backend, ROOT, dict(env, APP_ENV="local", REGISTRATION_DEMO="memory", DEMO_ADMIN_PASSWORD=password), api_url + "/api/health"):
        with service(frontend, FRONTEND, dict(env, APP_ENV="local", REGISTRATION_DEMO="1"), ui_url):
            flow(ui_url, password)
    # Tanpa DB: hanya render rute dan uji penolakan sesi kosong.
    with service(backend, ROOT, dict(env, APP_ENV="local", ACCOUNTS_ENABLED="1"), api_url + "/api/health"):
        with service(frontend, FRONTEND, dict(env, APP_ENV="local", ACCOUNTS_ENABLED="1"), ui_url):
            with httpx.Client(base_url=ui_url, trust_env=False, timeout=10) as client:
                assert 'href="/masuk"' in request(client, "GET", "/").text
                for path, label in (("/masuk", "Masuk ke akun"), ("/aktivasi", "Aktivasi akun"),
                                    ("/admin", "Dashboard admin"), ("/mahasiswa", "Dashboard mahasiswa"),
                                    ("/admin/mahasiswa", "Tambah mahasiswa"), ("/admin/riwayat", "Riwayat kehadiran"),
                                    ("/mahasiswa/riwayat", "Riwayat kehadiran")):
                    assert label in request(client, "GET", path).text.replace("<!-- -->", "")
                request(client, "GET", "/api/v1/dashboard", 401)
                request(client, "GET", "/api/v1/admin/students", 401)
                request(client, "GET", "/api/v1/admin/attendance?date=2026-12-27", 401)
                request(client, "GET", "/api/v1/me/attendance?date=2026-12-27", 401)
            print("Lulus: rute akun opt-in dan dashboard menolak sesi kosong.", flush=True)
    with service(backend, ROOT, dict(env, APP_ENV="server", REGISTRATION_DEMO="memory"), api_url + "/api/health"):
        with service(frontend, FRONTEND, dict(env, APP_ENV="server", REGISTRATION_DEMO="1"), ui_url):
            with httpx.Client(base_url=ui_url, trust_env=False, timeout=10) as client:
                assert 'href="/login"' not in request(client, "GET", "/").text
                assert 'href="/masuk"' not in request(client, "GET", "/").text
                for path in ("/login", "/students", "/register", "/attendance", "/history", "/masuk", "/aktivasi", "/admin", "/mahasiswa", "/admin/mahasiswa", "/admin/riwayat", "/mahasiswa/riwayat"):
                    request(client, "GET", path, 404)
                request(client, "GET", "/api/admin/enrollments", 404)
                request(client, "GET", "/api/v1/dashboard", 404)
                request(client, "GET", "/api/v1/admin/attendance?date=2026-12-27", 404)
                request(client, "GET", "/api/v1/me/attendance?date=2026-12-27", 404)
            print("Lulus: UI dan API simulasi tidak aktif di mode server.", flush=True)
    print("Uji HTTP integrasi selesai. Tidak menggunakan database atau kamera.")


if __name__ == "__main__":
    main()
