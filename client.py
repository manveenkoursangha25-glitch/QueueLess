
import socket
import json

HOST = "127.0.0.1"
PORT = 5050


def connect_to_server():

    try:
        client = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        client.connect((HOST, PORT))

        print("Connected to QueueLess Server!")

        request = {
            "action": "test_connection",
            "client": "QueueLess User"
        }

        message = json.dumps(request) + "\n"
        client.sendall(message.encode())

        print("Request sent successfully!")

        response_data = b""

        while b"\n" not in response_data:
            chunk = client.recv(1024)

            if not chunk:
                raise ConnectionError("Server disconnected")

            response_data += chunk

        response = json.loads(
            response_data.split(b"\n", 1)[0].decode()
        )

        print("\nServer Response:")
        print(response)

        client.close()

    except ConnectionRefusedError:
        print("Could not connect to server!")

    except Exception as error:
        print("Error:", error)


if __name__ == "__main__":
    connect_to_server()
