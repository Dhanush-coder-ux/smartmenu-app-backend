"""Unit tests for repository layer."""
import uuid
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.shop import Shop
from app.models.category import Category
from app.core.security import hash_password
from app.repositories.user_repository import UserRepository
from app.repositories.shop_repository import ShopRepository
from app.repositories.category_repository import CategoryRepository


@pytest.mark.asyncio
async def test_create_and_get_user(db: AsyncSession):
    repo = UserRepository(db)
    user = await repo.create(
        full_name="Jane Doe",
        email="jane@example.com",
        password_hash=hash_password("Password1"),
        role=UserRole.SHOP_OWNER,
    )
    assert user.id is not None
    assert user.email == "jane@example.com"

    fetched = await repo.get_by_id(user.id)
    assert fetched is not None
    assert fetched.full_name == "Jane Doe"


@pytest.mark.asyncio
async def test_get_user_by_email(db: AsyncSession):
    repo = UserRepository(db)
    await repo.create(
        full_name="Bob", email="bob@example.com",
        password_hash=hash_password("Pass1word"), role=UserRole.SHOP_OWNER,
    )
    user = await repo.get_by_email("bob@example.com")
    assert user is not None
    assert user.full_name == "Bob"


@pytest.mark.asyncio
async def test_email_exists(db: AsyncSession):
    repo = UserRepository(db)
    assert not await repo.email_exists("nobody@example.com")
    await repo.create(
        full_name="Alice", email="alice@example.com",
        password_hash=hash_password("Pass1word"), role=UserRole.SHOP_OWNER,
    )
    assert await repo.email_exists("alice@example.com")


@pytest.mark.asyncio
async def test_create_shop_and_get_by_slug(db: AsyncSession, test_user: User):
    repo = ShopRepository(db)
    shop = await repo.create(
        owner_id=test_user.id,
        shop_name="Tasty Corner",
        slug="tasty-corner",
    )
    assert shop.slug == "tasty-corner"

    found = await repo.get_by_slug("tasty-corner")
    assert found is not None
    assert found.shop_name == "Tasty Corner"


@pytest.mark.asyncio
async def test_slug_uniqueness(db: AsyncSession, test_user: User):
    repo = ShopRepository(db)
    await repo.create(owner_id=test_user.id, shop_name="S1", slug="unique-slug")
    assert await repo.slug_exists("unique-slug")
    assert not await repo.slug_exists("other-slug")


@pytest.mark.asyncio
async def test_category_repo_filter_by_shop(db: AsyncSession, test_user: User):
    shop_repo = ShopRepository(db)
    shop = await shop_repo.create(owner_id=test_user.id, shop_name="My Shop", slug="my-shop")

    cat_repo = CategoryRepository(db)
    await cat_repo.create(shop_id=shop.id, name="Starters", display_order=1)
    await cat_repo.create(shop_id=shop.id, name="Mains", display_order=2)

    # Different shop
    shop2 = await shop_repo.create(owner_id=test_user.id, shop_name="Other", slug="other-shop")
    await cat_repo.create(shop_id=shop2.id, name="Drinks", display_order=1)

    cats, total = await cat_repo.get_by_shop(shop.id)
    assert total == 2
    names = [c.name for c in cats]
    assert "Starters" in names
    assert "Mains" in names
    assert "Drinks" not in names
