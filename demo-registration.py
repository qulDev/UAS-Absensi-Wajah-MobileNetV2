"""Jalankan simulasi satu proses API tanpa Docker. Hanya di loopback."""
import getpass
import os
from pathlib import Path
import subprocess
import sys
import time


def main():
    root = Path(__file__).resolve().parent
    password = getpass.getpass("Buat sandi sementara admin (minimal 12 karakter): ")
    if len(password) < 12:
        sys.exit("Sandi terlalu pendek.")
    if os.getenv("APP_ENV") == "server":
        sys.exit("Simulasi hanya tersedia di laptop.")
    api_env = dict(os.environ, REGISTRATION_DEMO="memory", DEMO_ADMIN_PASSWORD=password)
    ui_env = dict(os.environ, API_ORIGIN="http://127.0.0.1:8017", REGISTRATION_DEMO="1")
    ui_env.pop("DEMO_ADMIN_PASSWORD", None)
    processes = []
    try:
        processes.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app.main:app",
             "--host", "127.0.0.1", "--port", "8017", "--no-access-log"],
            cwd=root, env=api_env))
        processes.append(subprocess.Popen(
            ["node", "node_modules/next/dist/bin/next", "dev", "--webpack",
             "--hostname", "127.0.0.1", "--port", "3017"],
            cwd=root / "frontend", env=ui_env))
        print("Setelah siap, buka http://localhost:3017/login. Tekan Ctrl+C untuk berhenti.")
        while all(p.poll() is None for p in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
            process.wait()


if __name__ == "__main__":
    main()
