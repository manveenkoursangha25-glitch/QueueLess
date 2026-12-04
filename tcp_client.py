
import socket
import json
import os

# Local settings remain the defaults.
# Cloud settings can be supplied through environment variables.
HOST = os.environ.get("TCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("TCP_PORT", "5050"))


def send_request(request):

    client = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    client.settimeout(10)

    try:
        client.connect((HOST, PORT))

        message = json.dumps(request) + "\n"
        client.sendall(message.encode("utf-8"))

        response_data = b""

        while b"\n" not in response_data:

            chunk = client.recv(4096)

            if not chunk:
                raise ConnectionError("Server disconnected")

            response_data += chunk

            if len(response_data) > 1_000_000:
                raise ValueError("Response is too large")

        response = json.loads(
            response_data.split(b"\n", 1)[0].decode("utf-8")
        )

        return response

    finally:
        client.close()
