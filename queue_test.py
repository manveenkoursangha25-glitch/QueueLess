
from queue_manager import QueueManager

# Create queue system
queue = QueueManager()

print("\n===== QUEUELESS TEST =====\n")

# Register customers
customer1 = queue.generate_token(
    "Alice", "General Consultation"
)

customer2 = queue.generate_token(
    "Bob", "Bank Service"
)

customer3 = queue.generate_token(
    "Charlie", "General Consultation",
    priority=True
)

customer4 = queue.generate_token(
    "David", "Student Services"
)

# Display generated tokens
print("Generated Tokens:")

for customer in [customer1, customer2, customer3, customer4]:
    print(customer["token"], "-", customer["customer"])

# Display queue positions
print("\nQueue Positions:")

for customer in [customer1, customer2, customer3, customer4]:
    token_id = customer["token"]
    status = queue.get_token_status(token_id)

    print(token_id, "Position:", status["position"])

# Call next customer
print("\nAdmin Calling Next Customer:")

result = queue.call_next_customer()
print(result)

# Complete current customer
print("\nCompleting Service:")
print(queue.complete_current_customer())

# Display remaining queue
print("\nRemaining Waiting Customers:")

for customer in queue.get_all_waiting():
    print(customer["token"], "-", customer["customer"])

print("\n===== TEST COMPLETED =====")
