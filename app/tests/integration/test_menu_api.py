"""Integration tests for shop + categories + menu items API."""
import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.models.user import User


def _auth_headers(user: User) -> dict:
    token = create_access_token(str(user.id), extra={"role": user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_shop(client: AsyncClient, test_user: User):
    resp = await client.post(
        "/api/v1/shop",
        json={"shop_name": "Curry Palace", "slug": "curry-palace"},
        headers=_auth_headers(test_user),
    )
    assert resp.status_code == 201
    assert resp.json()["slug"] == "curry-palace"


@pytest.mark.asyncio
async def test_create_duplicate_shop_rejected(client: AsyncClient, test_user: User):
    headers = _auth_headers(test_user)
    await client.post("/api/v1/shop", json={"shop_name": "S1", "slug": "shop-one"}, headers=headers)
    resp = await client.post("/api/v1/shop", json={"shop_name": "S2", "slug": "shop-two"}, headers=headers)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_create_category(client: AsyncClient, test_user: User):
    headers = _auth_headers(test_user)
    await client.post("/api/v1/shop", json={"shop_name": "My Shop", "slug": "my-shop"}, headers=headers)
    resp = await client.post(
        "/api/v1/categories",
        json={"name": "Starters", "display_order": 1},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "Starters"


@pytest.mark.asyncio
async def test_list_categories(client: AsyncClient, test_user: User):
    headers = _auth_headers(test_user)
    await client.post("/api/v1/shop", json={"shop_name": "My Shop", "slug": "ms"}, headers=headers)
    await client.post("/api/v1/categories", json={"name": "Soups"}, headers=headers)
    await client.post("/api/v1/categories", json={"name": "Mains"}, headers=headers)

    resp = await client.get("/api/v1/categories", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2


@pytest.mark.asyncio
async def test_create_menu_item(client: AsyncClient, test_user: User):
    headers = _auth_headers(test_user)
    await client.post("/api/v1/shop", json={"shop_name": "Food Hub", "slug": "food-hub"}, headers=headers)
    resp = await client.post(
        "/api/v1/menu-items",
        json={"name": "Paneer Tikka", "price": 12.99, "is_veg": True},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Paneer Tikka"
    assert data["is_veg"] is True


@pytest.mark.asyncio
async def test_filter_veg_items(client: AsyncClient, test_user: User):
    headers = _auth_headers(test_user)
    await client.post("/api/v1/shop", json={"shop_name": "F", "slug": "f-shop"}, headers=headers)
    await client.post("/api/v1/menu-items", json={"name": "Veg Curry", "price": 8.0, "is_veg": True}, headers=headers)
    await client.post("/api/v1/menu-items", json={"name": "Chicken Curry", "price": 10.0, "is_veg": False}, headers=headers)

    resp = await client.get("/api/v1/menu-items?is_veg=true", headers=headers)
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Veg Curry"
