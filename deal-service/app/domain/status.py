STATES: dict[str, str | None] = {
    "new": "in_progress",
    "in_progress": "closed",
    "closed": None,
}


def advance_status(current: str) -> str:
    if current not in STATES:
        raise ValueError(f"Неизвестный статус: {current}")
    next_status = STATES[current]
    if next_status is None:
        raise ValueError("Закрытую сделку нельзя перевести дальше")
    return next_status
