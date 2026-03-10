from fastapi import APIRouter, Depends, HTTPException, Query, status
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db_depends import get_async_db
from app.models.orders import Order as OrderModel, OrderItem as OrderItemModel
from app.models.products import Product as ProductModel
from app.models.users import User as UserModel
from app.auth import get_current_user, get_current_buyer
from app.schemas import Order as OrderSchema, OrderCreate, OrderItemCreate

router = APIRouter(
    prefix="/orders",
    tags=["orders"],
)


def _require_buyer(user: UserModel) -> None:
    if user.role != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can create orders",
        )


def _require_admin_or_owner(order: OrderModel, user: UserModel) -> None:
    if user.role == "admin":
        return
    if order.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        )


def _ensure_items_unique(items: list[OrderItemCreate]) -> None:
    seen: set[int] = set()
    for item in items:
        if item.product_id in seen:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate product_id in items",
            )
        seen.add(item.product_id)


def _calc_total_amount(items: list[OrderItemModel]) -> Decimal:
    return sum((item.total_price for item in items), Decimal("0.00"))
