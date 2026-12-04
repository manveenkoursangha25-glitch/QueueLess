
import os
import threading
import subprocess
import sys

from server import start_server


def run_tcp_server():
    start_server()


if __name__ == "__main__":

    # Start the TCP server in the background.
    tcp_thread = threading.Thread(
        target=run_tcp_server,
        daemon=True
    )

    tcp_thread.start()

    print("QueueLess TCP server started.")

    # Start the public Flask application.
    port = os.environ.get("PORT", "5000")

    subprocess.run([
        sys.executable,
        "-m",
        "gunicorn",
        "--workers",
        "1",
        "--threads",
        "4",
        "--bind",
        f"0.0.0.0:{port}",
        "app:app"
    ])
