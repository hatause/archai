from time import monotonic

from fastapi import HTTPException, Request

rates: dict[str, list[float]] = {}


def limit(key: str, n: int) -> None:
    stamp = monotonic()
    if len(rates) > 2048:
        for old in list(rates):
            if rates[old][-1] < stamp - 60:
                rates.pop(old)
    recent = [v for v in rates.get(key, []) if v > stamp - 60]
    if len(recent) >= n:
        raise HTTPException(429, "Слишком много запросов. Подожди минуту.")
    rates[key] = recent + [stamp]


def address(request: Request) -> str:
    return request.client.host if request.client else "unknown"
