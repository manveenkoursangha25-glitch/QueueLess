
import socket
import threading
import json
import os

from queue_manager import QueueManager
import database


# Local defaults; cloud configuration can override them.
HOST = os.environ.get("TCP_BIND_HOST", "127.0.0.1")
PORT = int(os.environ.get("TCP_PORT", "5050"))

# One shared queue manager for all client connections.
queue_manager = QueueManager()


def process_request(request):

    action = request.get("action")

    # REGISTER NEW CUSTOMER
    if action == "register":

        customer = request.get("customer", "").strip()
        service = request.get("service", "").strip()
        priority = request.get("priority", False)

        if not customer or not service:
            return {
                "error": "Customer name and service are required"
            }

        result = queue_manager.generate_token(
            customer,
            service,
            priority
        )

        return {
            "message": "Token generated successfully",
            "token": result["token"],
            "cancel_secret": result["cancel_secret"]
        }

    # CHECK TOKEN STATUS
    elif action == "status":

        token_id = request.get("token", "").strip().upper()

        return queue_manager.get_token_status(token_id)

    # CANCEL TOKEN WITH PRIVATE CODE
    elif action == "cancel":

        token_id = request.get("token", "").strip().upper()
        cancel_secret = request.get("cancel_secret", "")

        return queue_manager.cancel_token(
            token_id,
            cancel_secret
        )

    # CALL NEXT CUSTOMER
    elif action == "call_next":

        return queue_manager.call_next_customer()

    # COMPLETE CURRENT SERVICE
    elif action == "complete":

        return queue_manager.complete_current_customer()

    # GET WAITING CUSTOMERS
    elif action == "waiting":

        return {
            "customers": queue_manager.get_all_waiting()
        }

    # GET CURRENT CUSTOMER
    elif action == "current":

        return {
            "customer": queue_manager.get_current_customer()
        }

    # QUEUE SUMMARY
    elif action == "summary":

        return queue_manager.get_queue_summary()

    # GENERAL ANALYTICS
    elif action == "analytics":

        return queue_manager.get_queue_analytics()

    # SERVICE-WISE ANALYTICS
    elif action == "service_analytics":

        return {
            "services": queue_manager.get_service_analytics()
        }

    # PEAK-HOUR ANALYTICS
    elif action == "peak_hour_analytics":

        return queue_manager.get_peak_hour_analytics()

    # QUEUE HISTORY
    elif action == "history":

        customers = database.get_all_customers()

        return {
            "customers": customers
        }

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

                while b"\n" in buffer:

                    message, buffer = buffer.split(b"\n", 1)

                    if not message.strip():
                        continue

                    try:

                        request = json.loads(
                            message.decode("utf-8")
                        )

                        response = process_request(request)

                    except json.JSONDecodeError:

                        response = {
                            "error": "Invalid JSON request"
                        }

                    except Exception as error:

                        print(
                            "Request processing error:",
                            error
                        )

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

        print(
            f"Client connection error {address}: {error}"
        )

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

    database.initialize_database()
    start_server()
