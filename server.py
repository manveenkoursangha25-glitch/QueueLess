
import socket
import threading
import json

from queue_manager import QueueManager
import database


HOST = "127.0.0.1"
PORT = 5050

# One shared queue manager for all client connections
queue_manager = QueueManager()


def process_request(request):

    action = request.get("action")

    # 1. Register a new customer
    if action == "register":

        customer = request.get("customer", "").strip()
        service = request.get("service", "").strip()
        priority = request.get("priority", False)

        if not customer or not service:
            return {
                "error": "Customer name and service are required"
            }

        token = queue_manager.generate_token(
            customer,
            service,
            priority
        )

        return {
            "message": "Token generated successfully",
            "token": token
        }

    # 2. Check token status
    elif action == "status":

        token_id = request.get("token", "").strip().upper()

        return queue_manager.get_token_status(token_id)

    # 3. Cancel a token
    elif action == "cancel":

        token_id = request.get("token", "").strip().upper()

        return queue_manager.cancel_token(token_id)

    # 4. Call the next customer
    elif action == "call_next":

        return queue_manager.call_next_customer()

    # 5. Complete current service
    elif action == "complete":

        return queue_manager.complete_current_customer()

    # 6. Get all waiting customers
    elif action == "waiting":

        return {
            "customers": queue_manager.get_all_waiting()
        }

    # 7. Get currently serving customer
    elif action == "current":

        return {
            "customer": queue_manager.get_current_customer()
        }

    # 8. Get queue summary
    elif action == "summary":

        return queue_manager.get_queue_summary()

    # 9. Get queue analytics
    elif action == "analytics":

        return queue_manager.get_queue_analytics()

    # 10. Get service-wise analytics
    elif action == "service_analytics":

        return {
            "services": queue_manager.get_service_analytics()
        }

    # 11. Get peak-hour analytics
    elif action == "peak_hour_analytics":

        return queue_manager.get_peak_hour_analytics()

    # 12. Get complete queue history from SQLite
    elif action == "history":

        customers = database.get_all_customers()

        return {
            "customers": customers
        }

    # Unknown request
    else:

        return {
            "error": "Invalid action"
        }


def handle_client(client_socket, address):

    print(f"Client connected: {address}")

    try:

        with client_socket:

            buffer = b""

            while True:

                data = client_socket.recv(4096)

                if not data:
                    break

                buffer += data

                # Process newline-separated JSON requests
                while b"\n" in buffer:

                    message, buffer = buffer.split(b"\n", 1)

                    if not message.strip():
                        continue

                    try:

                        request = json.loads(message.decode("utf-8"))

                        response = process_request(request)

                    except json.JSONDecodeError:

                        response = {
                            "error": "Invalid JSON request"
                        }

                    except Exception as error:

                        print("Request processing error:", error)

                        response = {
                            "error": "Server failed to process request"
                        }

                    response_data = (
                        json.dumps(response, default=str) + "\n"
                    )

                    client_socket.sendall(
                        response_data.encode("utf-8")
                    )

    except Exception as error:

        print(f"Client connection error {address}: {error}")

    finally:

        print(f"Client disconnected: {address}")


def start_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))

    server.listen(10)

    print("===================================")
    print("       QueueLess TCP Server")
    print("===================================")
    print(f"Server running on {HOST}:{PORT}")
    print("Waiting for client connections...")
    print("===================================")

    try:

        while True:

            client_socket, address = server.accept()

            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, address),
                daemon=True
            )

            client_thread.start()

    except KeyboardInterrupt:

        print("\nQueueLess TCP Server stopped.")

    finally:

        server.close()


if __name__ == "__main__":

    start_server()
