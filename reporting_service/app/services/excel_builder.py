from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font


def _header_row(ws, headers: list[str]) -> None:
    for col, title in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=title)
        cell.font = Font(bold=True)


def workbook_to_bytes(workbook: Workbook) -> BytesIO:
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


def properties_workbook(properties: list[dict]) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Объекты"
    _header_row(
        ws,
        [
            "ID объекта",
            "Адрес",
            "Тип",
            "Площадь",
            "Цена",
            "Статус",
            "Агент (ФИО)",
            "Дата публикации",
        ],
    )
    for _row_idx, p in enumerate(properties, start=2):
        ws.append(
            [
                p.get("id"),
                p.get("address"),
                p.get("type"),
                float(p.get("area", 0)),
                float(p.get("price", 0)),
                p.get("status"),
                p.get("agent_name"),
                p.get("published_at") or "",
            ]
        )
    return wb


def deals_workbook(deals: list[dict]) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Сделки"
    _header_row(
        ws,
        [
            "ID сделки",
            "Объект",
            "Клиент",
            "Агент",
            "Статус",
            "Сумма",
            "Комиссия",
            "Создана",
            "Закрыта",
        ],
    )
    for d in deals:
        ws.append(
            [
                d.get("id"),
                d.get("property_address"),
                d.get("client_name"),
                d.get("agent_name"),
                d.get("status"),
                float(d.get("amount", 0)),
                float(d.get("commission", 0)),
                d.get("created_at"),
                d.get("closed_at") or "",
            ]
        )
    return wb


def agents_workbook(rows: list[dict[str, Any]]) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Агенты"
    _header_row(
        ws,
        ["Агент", "Объектов", "Показов", "Сделок", "Закрыто", "Сумма", "Комиссия"],
    )
    for r in rows:
        ws.append(
            [
                r["agent"],
                r["properties"],
                r["viewings"],
                r["deals"],
                r["closed"],
                r["amount_closed"],
                r["commission"],
            ]
        )
    return wb


def revenue_workbook(rows: list[dict[str, Any]]) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Выручка"
    _header_row(ws, ["Период", "Число закрытых сделок", "Сумма сделок", "Комиссия агентства"])
    for r in rows:
        ws.append([r["period"], r["closed_deals"], r["deals_amount"], r["commission"]])
    return wb
