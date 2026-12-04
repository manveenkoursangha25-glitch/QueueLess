
from queue_manager import QueueManager
import database

print("\n===== QUEUELESS INTEGRATION TEST =====")

# Create queue manager
queue = QueueManager()

# Register customers
print("\n1. Registering customers...")

customer1 = queue.generate_token(
    "Alice", "Hospital", False
)

customer2 = queue.generate_token(
    "Bob", "Bank", False
)

customer3 = queue.generate_token(
    "Charlie", "University", True
)

print("Generated:", customer1["token"])
print("Generated:", customer2["token"])
print("Generated:", customer3["token"])

# Check queue positions
print("\n2. Checking queue positions...")

for customer in [customer1, customer2, customer3]:

    token_id = customer["token"]

    print(
        token_id,
        "Position:",
        queue.get_position(token_id)
    )

# Call next customer
print("\n3. Admin calling next customer...")

result = queue.call_next_customer()
print(result)

# Complete service
print("\n4. Completing customer service...")

print(queue.complete_current_customer())

# Check database records
print("\n5. Checking saved database records...")

customers = database.get_all_customers()

for customer in customers:
    print(
        customer["token"],
        customer["customer_name"],
        customer["status"]
    )

print("\n===== TEST COMPLETED =====")
