"""
Public customer-facing menu APIs — no authentication required.
Responses are Redis-cached for performance.
"""
from __future__ import annotations

import json
from datetime import date

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_db, get_redis
from app.models.menu_item import MenuItem
from app.models.offer import Offer
from app.repositories.category_repository import CategoryRepository
from app.repositories.menu_item_repository import MenuItemRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.shop_repository import ShopRepository
from app.schemas.category import CategoryOut
from app.schemas.menu_item import MenuItemOut
from app.schemas.offer import OfferOut
from app.schemas.shop import ShopPublicOut

router = APIRouter(prefix="/public", tags=["Public Menu"])

CACHE_TTL = settings.REDIS_CACHE_TTL


async def _cached(redis: aioredis.Redis, key: str):
    val = await redis.get(key)
    return json.loads(val) if val else None


async def _cache_set(redis: aioredis.Redis, key: str, data):
    await redis.setex(key, CACHE_TTL, json.dumps(data, default=str))


@router.get("/menu/{slug}", summary="Full public menu for a shop")
async def public_menu(
    slug: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    cache_key = f"public:menu:{slug}"
    cached = await _cached(redis, cache_key)
    if cached:
        return cached

    shop_repo = ShopRepository(db)
    shop = await shop_repo.get_by_slug(slug)
    if not shop or not shop.is_active:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Shop not found")

    cat_repo = CategoryRepository(db)
    item_repo = MenuItemRepository(db)

    cats, _ = await cat_repo.get_by_shop(shop.id, limit=200)
    items, _ = await item_repo.get_by_shop(shop.id, is_available=True, limit=500)

    result = {
        "shop": ShopPublicOut.model_validate(shop).model_dump(),
        "categories": [CategoryOut.model_validate(c).model_dump() for c in cats],
        "menu_items": [MenuItemOut.model_validate(i).model_dump() for i in items],
    }
    await _cache_set(redis, cache_key, result)
    return result


@router.get("/categories/{slug}", summary="Categories for a shop")
async def public_categories(
    slug: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    cache_key = f"public:categories:{slug}"
    cached = await _cached(redis, cache_key)
    if cached:
        return cached

    shop = await ShopRepository(db).get_by_slug(slug)
    if not shop:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Shop not found")

    cats, _ = await CategoryRepository(db).get_by_shop(shop.id, limit=200)
    result = [CategoryOut.model_validate(c).model_dump() for c in cats]
    await _cache_set(redis, cache_key, result)
    return result


@router.get("/offers/{slug}", summary="Active offers for a shop")
async def public_offers(
    slug: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    cache_key = f"public:offers:{slug}"
    cached = await _cached(redis, cache_key)
    if cached:
        return cached

    shop = await ShopRepository(db).get_by_slug(slug)
    if not shop:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Shop not found")

    offers, _ = await OfferRepository(db).get_by_shop(shop.id, active_only=True, limit=50)
    result = [OfferOut.model_validate(o).model_dump() for o in offers]
    await _cache_set(redis, cache_key, result)
    return result


@router.get("/featured/{slug}", summary="Featured menu items for a shop")
async def public_featured(
    slug: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    cache_key = f"public:featured:{slug}"
    cached = await _cached(redis, cache_key)
    if cached:
        return cached

    shop = await ShopRepository(db).get_by_slug(slug)
    if not shop:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Shop not found")

    items, _ = await MenuItemRepository(db).get_by_shop(
        shop.id, is_featured=True, is_available=True, limit=20
    )
    result = [MenuItemOut.model_validate(i).model_dump() for i in items]
    await _cache_set(redis, cache_key, result)
    return result


@router.get("/search", summary="Search menu items across a shop")
async def public_search(
    slug: str = Query(...),
    q: str = Query(..., min_length=1),
    is_veg: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    shop = await ShopRepository(db).get_by_slug(slug)
    if not shop:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Shop not found")

    items, total = await MenuItemRepository(db).get_by_shop(
        shop.id,
        search=q,
        is_veg=is_veg,
        is_available=True,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [MenuItemOut.model_validate(i).model_dump() for i in items],
    }
