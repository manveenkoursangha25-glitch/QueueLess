
import socket
import json

HOST = "127.0.0.1"
PORT = 5050


def send_request(request):

    client = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    client.settimeout(5)

    try:
        client.connect((HOST, PORT))

        message = json.dumps(request) + "\n"
        client.sendall(message.encode())

        response_data = b""

        while b"\n" not in response_data:

            chunk = client.recv(4096)

            if not chunk:
                raise ConnectionError("Server disconnected")

            response_data += chunk

        response = json.loads(
            response_data.split(b"\n", 1)[0].decode()
        )

        return response

    finally:
        client.close()
