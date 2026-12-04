
from queue_manager import QueueManager

print("\n===== DATABASE PERSISTENCE TEST =====")

# Create a fresh queue manager
queue = QueueManager()

print("\nRestored waiting customers:")

customers = queue.get_all_waiting()

for customer in customers:

    print(
        customer["token"],
        "-",
        customer["customer"],
        "-",
        customer["status"]
    )

print("\nPersistence test completed!")
