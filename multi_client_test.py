
import socket
import json
import threading

HOST = "127.0.0.1"
PORT = 5050


def simulate_user(user_id):

    try:
        client = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        client.connect((HOST, PORT))

        request = {
            "action": "test_connection",
            "user": f"Customer {user_id}"
        }

        message = json.dumps(request) + "\n"
        client.sendall(message.encode())

        response_data = b""

        while b"\n" not in response_data:
            chunk = client.recv(1024)

            if not chunk:
                break

            response_data += chunk

        if response_data:
            response = json.loads(
                response_data.split(b"\n", 1)[0].decode()
            )

            print(f"Customer {user_id}: {response['status']}")

        client.close()

    except Exception as error:
        print(f"Customer {user_id}: Error - {error}")


# Create multiple customers
threads = []

print("Starting multiple QueueLess users...\n")

for i in range(1, 6):

    thread = threading.Thread(
        target=simulate_user,
        args=(i,)
    )

    threads.append(thread)
    thread.start()


# Wait for all customers
for thread in threads:
    thread.join()

print("\nAll customers completed their requests!")
