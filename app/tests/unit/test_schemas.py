"""Unit tests for Pydantic schemas validation."""
import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest
from app.schemas.menu_item import MenuItemCreate
from app.schemas.offer import OfferCreate
from datetime import date, timedelta


def test_register_weak_password_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(full_name="Test", email="t@t.com", password="simple")


def test_register_no_uppercase_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(full_name="Test", email="t@t.com", password="password1")


def test_register_valid():
    r = RegisterRequest(full_name="John Doe", email="john@example.com", password="SecurePass1")
    assert r.email == "john@example.com"


def test_menu_item_offer_price_must_be_less():
    with pytest.raises(ValidationError):
        MenuItemCreate(name="Burger", price=10.0, offer_price=15.0)


def test_menu_item_discount_auto_computed():
    item = MenuItemCreate(name="Burger", price=100.0, offer_price=75.0)
    assert item.discount_percentage == 25.0


def test_offer_end_date_must_be_after_start():
    today = date.today()
    with pytest.raises(ValidationError):
        OfferCreate(
            title="Promo", discount_percentage=10,
            start_date=today, end_date=today - timedelta(days=1)
        )


def test_offer_valid():
    today = date.today()
    o = OfferCreate(
        title="Summer Sale", discount_percentage=20,
        start_date=today, end_date=today + timedelta(days=7)
    )
    assert o.discount_percentage == 20
