from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db_depends import get_db
from app.db_depends import get_async_db
from app.models.categories import Category as CategoryModel
from app.models.products import Product as ProductModel
from app.schemas import Product, ProductCreate

from sqlalchemy.ext.asyncio import AsyncSession


# Создаём маршрутизатор для товаров
router = APIRouter(
    prefix="/products",
    tags=["products"],
)


@router.get("/", response_model=list[Product])
async def get_all_products(db: AsyncSession = Depends(get_async_db)):
    """
    Вывод всех товаров
    """
    stmt = select(ProductModel).where(ProductModel.is_active == True)  # noqa: E712
    products = (await db.scalars(stmt)).all()
    return products


@router.post("/", response_model=Product, status_code=status.HTTP_201_CREATED)
async def create_product(payload: ProductCreate, db: AsyncSession = Depends(get_async_db)):
    # 1) Проверка категории (существует и активна)
    stmt = select(CategoryModel).where(
        CategoryModel.id == payload.category_id,
        CategoryModel.is_active == True,  # noqa: E712
    )
    category = (await db.scalars(stmt)).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category not found or inactive",
        )

    # 2) Создание товара (is_active=True по умолчанию)
    product = ProductModel(**payload.model_dump(), is_active=True)

    # 3) Сохранение и возврат
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.get("/category/{category_id}", response_model=list[Product])
async def get_products_by_category(category_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Получение активных товаров по категории.
    """
    category_stmt = select(CategoryModel).where(
        CategoryModel.id == category_id,
        CategoryModel.is_active == True,  # noqa: E712
    )
    category = (await db.scalars(category_stmt)).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found or inactive",
        )

    stmt = select(ProductModel).where(
        ProductModel.category_id == category_id,
        ProductModel.is_active == True,  # noqa: E712
    )
    products = (await db.scalars(stmt)).all()
    return products



@router.get("/{product_id}", response_model=Product)
async def get_product(product_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Ищет активный товар, проверяет категорию и возвращает Product или ошибки 404/400..
    """
    stmt = select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active == True,  # noqa: E712
    )
    product = (await db.scalars(stmt)).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    category_stmt = select(CategoryModel).where(
        CategoryModel.id == product.category_id,
        CategoryModel.is_active == True,  # noqa: E712
    )
    category = (await db.scalars(category_stmt)).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category not found or inactive",
        )

    return product


@router.put("/{product_id}", response_model=Product)
async def update_product(
    product_id: int,
    payload: ProductCreate,
    db: AsyncSession = Depends(get_async_db),
):
    product_stmt = select(ProductModel).where(ProductModel.id == product_id)
    product = (await db.scalars(product_stmt)).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    category_stmt = select(CategoryModel).where(
        CategoryModel.id == payload.category_id,
        CategoryModel.is_active == True,  # noqa: E712
    )
    category = (await db.scalars(category_stmt)).first()
    if not category:
        raise HTTPException(status_code=400, detail="Category not found or inactive")

    await db.execute(
        update(ProductModel)
        .where(ProductModel.id == product_id)
        .values(**payload.model_dump())
    )
    await db.commit()
    await db.refresh(product)
    return product



@router.delete("/{product_id}")
async def delete_product(product_id: int, db: AsyncSession = Depends(get_async_db)):
    stmt = select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active == True,  # noqa: E712
    )
    product = (await db.scalars(stmt)).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    await db.execute(
        update(ProductModel)
        .where(ProductModel.id == product_id)
        .values(is_active=False)
    )
    await db.commit()
    return {"status": "success", "message": "Product marked as inactive"}

