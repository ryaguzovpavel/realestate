from datetime import UTC, date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reporting_service.app.clients.deal_client import DealClient, DealServiceError
from reporting_service.app.clients.property_client import PropertyClient, PropertyServiceError
from reporting_service.app.core.database import get_db
from reporting_service.app.models.report_log import ReportLog
from reporting_service.app.services.aggregations import (
    build_agents_report,
    build_revenue_report,
    filter_deals_by_created,
)
from reporting_service.app.services.excel_builder import (
    agents_workbook,
    deals_workbook,
    properties_workbook,
    revenue_workbook,
    workbook_to_bytes,
)

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

property_client = PropertyClient()
deal_client = DealClient()

REPORT_CATALOG = [
    {"id": "properties", "title": "Отчёт по объектам недвижимости", "format": "xlsx"},
    {"id": "deals", "title": "Отчёт по сделкам", "format": "xlsx"},
    {"id": "agents", "title": "Отчёт по агентам", "format": "xlsx"},
    {"id": "revenue", "title": "Отчёт по выручке", "format": "xlsx"},
]


def _parse_date_bound(value: date | None, end_of_day: bool = False) -> datetime | None:
    if value is None:
        return None
    if end_of_day:
        return datetime.combine(value, time.max, tzinfo=UTC)
    return datetime.combine(value, time.min, tzinfo=UTC)


async def _xlsx_file_response(
    workbook, filename: str, report_type: str, rows_count: int, db: AsyncSession
) -> StreamingResponse:
    buffer = workbook_to_bytes(workbook)
    db.add(ReportLog(report_type=report_type, rows_count=rows_count))
    await db.commit()
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("")
def list_reports() -> dict:
    return {"reports": REPORT_CATALOG}


@router.get("/logs")
async def report_logs(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(ReportLog).order_by(ReportLog.generated_at.desc()).limit(50))
    rows = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "report_type": r.report_type,
            "rows_count": r.rows_count,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/properties/export")
async def export_properties(db: AsyncSession = Depends(get_db)) -> StreamingResponse:
    try:
        properties = property_client.list_properties()
    except PropertyServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    wb = properties_workbook(properties)
    return await _xlsx_file_response(wb, "report_properties.xlsx", "properties", len(properties), db)


@router.get("/deals/export")
async def export_deals(
    date_from: date | None = Query(default=None, description="Начало периода (дата создания сделки)"),
    date_to: date | None = Query(default=None, description="Конец периода"),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    try:
        deals = deal_client.list_deals()
    except DealServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    deals = filter_deals_by_created(
        deals,
        _parse_date_bound(date_from, end_of_day=False),
        _parse_date_bound(date_to, end_of_day=True),
    )
    wb = deals_workbook(deals)
    return await _xlsx_file_response(wb, "report_deals.xlsx", "deals", len(deals), db)


@router.get("/agents/export")
async def export_agents(db: AsyncSession = Depends(get_db)) -> StreamingResponse:
    try:
        properties = property_client.list_properties()
        deals = deal_client.list_deals()
    except (PropertyServiceError, DealServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    rows = build_agents_report(properties, deals)
    wb = agents_workbook(rows)
    return await _xlsx_file_response(wb, "report_agents.xlsx", "agents", len(rows), db)


@router.get("/revenue/export")
async def export_revenue(db: AsyncSession = Depends(get_db)) -> StreamingResponse:
    try:
        deals = deal_client.list_deals()
    except DealServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    rows = build_revenue_report(deals)
    wb = revenue_workbook(rows)
    return await _xlsx_file_response(wb, "report_revenue.xlsx", "revenue", len(rows), db)
