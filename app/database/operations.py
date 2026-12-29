
from sqlalchemy import text
from app.database.connection import engine


def insert_customer():

    query = text("""
        INSERT INTO customers
        (customer_id, name, age, city)
        VALUES
        (:customer_id, :name, :age, :city)
    """)

    customer = {
        "customer_id": 4,
        "name": "Neha",
        "age": 25,
        "city": "Bangalore"
    }

    with engine.begin() as connection:
        connection.execute(query, customer)

    print("Customer inserted successfully!")


def fetch_customers():

    query = text("SELECT * FROM customers")

    with engine.connect() as connection:
        result = connection.execute(query)

        for row in result:
            print(row)


if __name__ == "__main__":
    insert_customer()
    fetch_customers()
