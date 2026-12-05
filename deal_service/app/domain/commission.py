from abc import ABC, abstractmethod


class CommissionStrategy(ABC):
    name: str

    @abstractmethod
    def calculate(self, amount: float) -> float:
        raise NotImplementedError


class PercentCommission(CommissionStrategy):
    name = "percent"

    def calculate(self, amount: float) -> float:
        return round(amount * 0.03, 2)


class FixedCommission(CommissionStrategy):
    name = "fixed"

    def calculate(self, amount: float) -> float:
        return 50_000.0


STRATEGIES: dict[str, CommissionStrategy] = {
    "percent": PercentCommission(),
    "fixed": FixedCommission(),
}


def strategy_for(name: str) -> CommissionStrategy:
    try:
        return STRATEGIES[name]
    except KeyError as exc:
        raise ValueError("Стратегия комиссии: percent или fixed") from exc
