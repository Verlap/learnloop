def without_null(value: str) -> str:
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("Null characters are not allowed")
    return value
