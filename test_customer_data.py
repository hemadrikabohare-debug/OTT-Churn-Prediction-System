
from database.customer_repository import (
    get_active_customers,
    get_customer_features
)

try:
    customers = get_active_customers()

    print("Total active customers:", len(customers))

    if customers:
        customer = customers[0]

        print("\nSelected customer:")
        print(customer)

        features = get_customer_features(
            customer["customer_id"]
        )

        print("\nCustomer features:")
        print(features)

    else:
        print("No active customers found.")

except Exception as error:
    print("Error:", error)
