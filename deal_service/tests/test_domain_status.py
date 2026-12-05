import pytest

from deal_service.app.domain.status import advance_status


def test_advance_status_happy_path():
    assert advance_status("new") == "in_progress"
    assert advance_status("in_progress") == "closed"


def test_advance_closed_raises():
    with pytest.raises(ValueError, match="Закрытую сделку"):
        advance_status("closed")


def test_advance_unknown_status_raises():
    with pytest.raises(ValueError, match="Неизвестный статус"):
        advance_status("")
