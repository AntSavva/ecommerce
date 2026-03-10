from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import Form
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CategoryCreate(BaseModel):
    """Schema for creating and updating a category."""

    name: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Category name (3-50 characters)",
    )
    parent_id: int | None = Field(
        None,
        description="Parent category ID, if this is a subcategory",
    )

    @field_validator("parent_id", mode="before")
    @classmethod
    def normalize_parent_id(cls, value):
        if value in (0, "0", ""):
            return None
        return value


class Category(BaseModel):
    """Schema returned for category data."""

    id: int = Field(..., description="Unique category ID")
    name: str = Field(..., description="Category name")
    parent_id: int | None = Field(None, description="Parent category ID, if any")
    is_active: bool = Field(..., description="Whether the category is active")

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    """Schema for creating and updating a product."""

    name: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Product name (3-100 characters)",
    )
    description: str | None = Field(
        None,
        max_length=500,
        description="Product description (up to 500 characters)",
    )
    price: Decimal = Field(
        gt=0,
        description="Product price (must be greater than 0)",
        decimal_places=2,
    )
    stock: int = Field(
        ...,
        ge=0,
        description="Available stock quantity (0 or more)",
    )
    category_id: int = Field(..., description="Category ID for this product")

    @classmethod
    def as_form(
        cls,
        name: Annotated[str, Form(...)],
        price: Annotated[Decimal, Form(...)],
        stock: Annotated[int, Form(...)],
        category_id: Annotated[int, Form(...)],
        description: Annotated[str | None, Form()] = None,
    ) -> "ProductCreate":
        return cls(
            name=name,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id,
        )


class Product(BaseModel):
    """Schema returned for product data."""

    id: int = Field(..., description="Unique product ID")
    name: str = Field(..., description="Product name")
    description: str | None = Field(None, description="Product description")
    price: Decimal = Field(
        ...,
        gt=0,
        decimal_places=2,
        description="Product price",
    )
    image_url: str | None = Field(None, description="Product image URL")
    stock: int = Field(..., description="Available stock quantity")
    category_id: int = Field(..., description="Category ID")
    is_active: bool = Field(..., description="Whether the product is active")

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: EmailStr = Field(description="User email")
    password: str = Field(min_length=8, description="Password (minimum 8 characters)")
    role: str = Field(
        default="buyer",
        pattern="^(buyer|seller)$",
        description="User role: buyer or seller",
    )


class User(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
    role: str

    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ReviewCreate(BaseModel):
    product_id: int = Field(..., description="Product ID for this review")
    comment: str | None = Field(
        None,
        max_length=1000,
        description="Review text (optional)",
    )
    grade: int = Field(..., ge=1, le=5, description="Rating from 1 to 5")


class Review(BaseModel):
    id: int = Field(..., description="Review ID")
    user_id: int = Field(..., description="ID of the user who wrote the review")
    product_id: int = Field(..., description="Product ID")
    comment: str | None = Field(None, description="Review text")
    comment_date: datetime = Field(..., description="Review creation date and time")
    grade: int = Field(..., description="Rating from 1 to 5")
    is_active: bool = Field(..., description="Whether the review is active")

    model_config = ConfigDict(from_attributes=True)


class ProductList(BaseModel):
    """Paginated product list response."""

    items: list[Product] = Field(description="Products for the current page")
    total: int = Field(ge=0, description="Total number of products")
    page: int = Field(ge=1, description="Current page number")
    page_size: int = Field(ge=1, description="Items per page")

    model_config = ConfigDict(from_attributes=True)


class OrderItemBase(BaseModel):
    product_id: int = Field(description="Product ID")
    quantity: int = Field(ge=1, description="Quantity")


class OrderItemCreate(OrderItemBase):
    pass


class OrderItem(BaseModel):
    id: int = Field(..., description="Order item ID")
    product_id: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1, description="Quantity")
    unit_price: Decimal = Field(..., decimal_places=2, description="Unit price")
    total_price: Decimal = Field(..., decimal_places=2, description="Line total price")

    model_config = ConfigDict(from_attributes=True)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(
        ...,
        min_length=1,
        description="Order items",
    )


class Order(BaseModel):
    id: int = Field(..., description="Order ID")
    user_id: int = Field(..., description="User ID")
    status: str = Field(..., description="Order status")
    total_amount: Decimal = Field(..., ge=0, decimal_places=2, description="Order total amount")
    created_at: datetime = Field(..., description="Order creation date and time")
    updated_at: datetime = Field(..., description="Order update date and time")
    items: list[OrderItem] = Field(default_factory=list, description="Order items")

    model_config = ConfigDict(from_attributes=True)


class CartItemBase(BaseModel):
    product_id: int = Field(description="Product ID")
    quantity: int = Field(ge=1, description="Quantity")


class CartItemCreate(CartItemBase):
    """Schema for adding a new product to the cart."""

    pass


class CartItemUpdate(BaseModel):
    """Schema for updating cart item quantity."""

    quantity: int = Field(..., ge=1, description="New quantity")


class CartItem(BaseModel):
    """Cart item with embedded product data."""

    id: int = Field(..., description="Cart item ID")
    quantity: int = Field(..., ge=1, description="Quantity")
    product: Product = Field(..., description="Product details")

    model_config = ConfigDict(from_attributes=True)


class Cart(BaseModel):
    """Full cart data for a user."""

    user_id: int = Field(..., description="User ID")
    items: list[CartItem] = Field(default_factory=list, description="Cart items")
    total_quantity: int = Field(..., ge=0, description="Total quantity of all items")
    total_price: Decimal = Field(..., ge=0, description="Total cart price")

    model_config = ConfigDict(from_attributes=True)
