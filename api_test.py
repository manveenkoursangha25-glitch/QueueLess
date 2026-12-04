
import socket
import json


HOST = "127.0.0.1"
PORT = 5050


def send_request(request):

    client = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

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


print("\n===== QUEUELESS API TEST =====")

# Register normal customer
print("\n1. Registering normal customer...")

alice = send_request({
    "action": "register",
    "customer": "Alice",
    "service": "Hospital",
    "priority": False
})

print(alice)

# Register priority customer
print("\n2. Registering priority customer...")

bob = send_request({
    "action": "register",
    "customer": "Bob",
    "service": "Bank",
    "priority": True
})

print(bob)

# Extract token numbers
alice_token = alice["token"]["token"]
bob_token = bob["token"]["token"]

# Check Alice's position
print("\n3. Checking Alice's position...")

print(send_request({
    "action": "status",
    "token": alice_token
}))

# Check waiting customers
print("\n4. Displaying waiting customers...")

print(send_request({
    "action": "waiting"
}))

# Call next customer
print("\n5. Admin calling next customer...")

print(send_request({
    "action": "call_next"
}))

# Check Bob's status
print("\n6. Checking Bob's status...")

print(send_request({
    "action": "status",
    "token": bob_token
}))

# Complete current customer
print("\n7. Completing current service...")

print(send_request({
    "action": "complete"
}))

print("\n===== API TEST COMPLETED =====")
