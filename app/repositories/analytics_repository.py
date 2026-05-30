import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models.analytics import Analytics
from app.repositories.base import BaseRepository


class AnalyticsRepository(BaseRepository[Analytics]):
    model = Analytics

    async def get_dashboard(self, shop_id: uuid.UUID) -> dict:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)
        month_start = today_start - timedelta(days=30)

        base = select(func.count()).select_from(Analytics).where(Analytics.shop_id == shop_id)

        total = (await self.session.execute(base)).scalar_one()
        unique = (
            await self.session.execute(
                select(func.count(func.distinct(Analytics.visitor_ip)))
                .select_from(Analytics)
                .where(Analytics.shop_id == shop_id)
            )
        ).scalar_one()
        today = (
            await self.session.execute(
                base.where(Analytics.scan_timestamp >= today_start)
            )
        ).scalar_one()
        week = (
            await self.session.execute(
                base.where(Analytics.scan_timestamp >= week_start)
            )
        ).scalar_one()
        month = (
            await self.session.execute(
                base.where(Analytics.scan_timestamp >= month_start)
            )
        ).scalar_one()

        # Top devices
        device_rows = await self.session.execute(
            select(Analytics.device_type, func.count().label("cnt"))
            .where(Analytics.shop_id == shop_id)
            .group_by(Analytics.device_type)
            .order_by(func.count().desc())
            .limit(5)
        )
        top_devices = [{"device": r[0], "count": r[1]} for r in device_rows]

        # Top browsers
        browser_rows = await self.session.execute(
            select(Analytics.browser, func.count().label("cnt"))
            .where(Analytics.shop_id == shop_id)
            .group_by(Analytics.browser)
            .order_by(func.count().desc())
            .limit(5)
        )
        top_browsers = [{"browser": r[0], "count": r[1]} for r in browser_rows]

        return {
            "total_scans": total,
            "unique_visitors": unique,
            "scans_today": today,
            "scans_this_week": week,
            "scans_this_month": month,
            "top_devices": top_devices,
            "top_browsers": top_browsers,
        }

    async def get_top_items(self, shop_id: uuid.UUID, limit: int = 10) -> list[dict]:
        rows = await self.session.execute(
            select(Analytics.viewed_item, func.count().label("cnt"))
            .where(Analytics.shop_id == shop_id, Analytics.viewed_item.isnot(None))
            .group_by(Analytics.viewed_item)
            .order_by(func.count().desc())
            .limit(limit)
        )
        return [{"item_name": r[0], "view_count": r[1]} for r in rows]
