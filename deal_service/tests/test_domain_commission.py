import pytest

from deal_service.app.domain.commission import strategy_for


def test_percent_commission_calculation():
    strategy = strategy_for("percent")
    assert strategy.calculate(1_000_000) == 30_000.0


def test_percent_commission_boundary_small_amount():
    strategy = strategy_for("percent")
    assert strategy.calculate(0.01) == 0.0


def test_fixed_commission_independent_of_amount():
    strategy = strategy_for("fixed")
    assert strategy.calculate(1) == 50_000.0
    assert strategy.calculate(99_999_999) == 50_000.0


def test_unknown_strategy_raises():
    with pytest.raises(ValueError, match="percent или fixed"):
        strategy_for("string")
