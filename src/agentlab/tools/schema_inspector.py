table_schemas = {
    "orders": {
        "order_id": "integer",
        "customer_id": "integer",
        "amount": "decimal",
        "order_date": "date"
    },
    "customers": {
        "customer_id": "integer",
        "customer_name": "string",
        "email": "string"
    }
}


def inspect_schema(table_name: str) -> dict:
    return table_schemas.get(
        table_name,
        {"error": "Table not found"}
    )

if __name__ == "__main__":
    print(inspect_schema("orders"))
    print(inspect_schema("customers"))
    print(inspect_schema("products"))