
import database

# Initialize database
database.initialize_database()

# Create sample customer
customer = {
    "token": "TEST001",
    "customer": "Alice",
    "service": "General Consultation",
    "priority": False,
    "status": "Waiting",
    "created_at": "2026-12-03 15:00:00"
}

# Save customer
database.save_customer(customer)

print("\nCustomer saved successfully!")

# Retrieve customer
result = database.get_customer("TEST001")

print("\nCustomer Details:")
print(result)

# Display all customers
print("\nAll Customers:")

for item in database.get_all_customers():
    print(item)
