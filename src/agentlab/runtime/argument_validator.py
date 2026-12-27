import inspect


import inspect


def validate_arguments(tool_function, arguments: dict):

    signature = inspect.signature(tool_function)
    parameters = signature.parameters

    # 1. Check missing required arguments
    for name, parameter in parameters.items():

        if parameter.default == inspect.Parameter.empty:
            if name not in arguments:
                return f"Missing required argument: {name}"

    # 2. Check unexpected arguments
    for name in arguments:

        if name not in parameters:
            return f"Unexpected argument: {name}"

    # 3. Check argument types
    for name, value in arguments.items():

        expected_type = parameters[name].annotation

        if expected_type != inspect.Parameter.empty:

            if not isinstance(value, expected_type):
                return (
                    f"Invalid type for '{name}': "
                    f"expected {expected_type.__name__}, "
                    f"received {type(value).__name__}"
                )

    return None

if __name__ == "__main__":

    def profile_data(
        table_name: str,
        sample_size: int = 100
    ) -> dict:
        pass

    print(validate_arguments(
    profile_data,
    {"table_name": "orders", "sample_size": "50"}
    ))

    print(validate_arguments(
        profile_data,
        {"table_name": "orders", "sample_size": 50}
    ))