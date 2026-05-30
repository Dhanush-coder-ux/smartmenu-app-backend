import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import AnalyticsDashboard, TopItemsOut
from app.services.shop_service import ShopService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


async def _get_shop_id(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
) -> uuid.UUID:
    shop = await ShopService(db).get_owner_shop(current_user.id)
    return shop.id


@router.get("/dashboard", response_model=AnalyticsDashboard,
            summary="Analytics overview dashboard")
async def dashboard(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    db: AsyncSession = Depends(get_db),
):
    repo = AnalyticsRepository(db)
    data = await repo.get_dashboard(shop_id)
    return AnalyticsDashboard(**data)


@router.get("/top-items", summary="Most viewed menu items")
async def top_items(
    limit: int = Query(10, ge=1, le=50),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    db: AsyncSession = Depends(get_db),
):
    repo = AnalyticsRepository(db)
    return await repo.get_top_items(shop_id, limit=limit)


@router.get("/scans", summary="Scan count over time (last 30 days)")
async def scan_trends(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date, timedelta
    from sqlalchemy import func, select, cast, Date
    from app.models.analytics import Analytics

    rows = await db.execute(
        select(
            cast(Analytics.scan_timestamp, Date).label("date"),
            func.count().label("scans"),
        )
        .where(
            Analytics.shop_id == shop_id,
            Analytics.scan_timestamp >= date.today() - timedelta(days=30),
        )
        .group_by(cast(Analytics.scan_timestamp, Date))
        .order_by(cast(Analytics.scan_timestamp, Date))
    )
    return [{"date": str(r.date), "scans": r.scans} for r in rows]


@router.get("/visitors", summary="Unique visitor count by day")
async def visitors(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date, timedelta
    from sqlalchemy import func, select, cast, Date, distinct
    from app.models.analytics import Analytics

    rows = await db.execute(
        select(
            cast(Analytics.scan_timestamp, Date).label("date"),
            func.count(distinct(Analytics.visitor_ip)).label("unique_visitors"),
        )
        .where(
            Analytics.shop_id == shop_id,
            Analytics.scan_timestamp >= date.today() - timedelta(days=30),
        )
        .group_by(cast(Analytics.scan_timestamp, Date))
        .order_by(cast(Analytics.scan_timestamp, Date))
    )
    return [{"date": str(r.date), "unique_visitors": r.unique_visitors} for r in rows]
