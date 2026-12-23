"""Run the built dashboard on an available loopback port."""

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def start():
    root = Path(__file__).resolve().parent
    if not (root / "frontend" / "dist" / "index.html").is_file():
        sys.exit("Dashboard bundle missing. In frontend, run npm ci and npm run build.")
    os.chdir(root)
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(variable, "2")
    import uvicorn

    from backend.main import app

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        for port in (8000, 8050, 0):
            try:
                sock.bind(("127.0.0.1", port))
                break
            except OSError:
                if not port:
                    raise
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="info"))
        print(
            f"\nFinSight AI is starting at {url}\nKeep this window open. Press Ctrl+C to stop.\n",
            flush=True,
        )

        def launch_browser():
            for _ in range(200):
                if server.started:
                    webbrowser.open(url)
                    return
                time.sleep(0.1)

        if not os.getenv("FINSIGHT_AI_NO_BROWSER"):
            threading.Thread(target=launch_browser, daemon=True).start()
        server.run(sockets=[sock])


if __name__ == "__main__":
    start()
