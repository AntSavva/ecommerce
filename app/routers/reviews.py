from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_buyer, get_current_user
from app.db_depends import get_async_db
from app.models.products import Product as ProductModel
from app.models.reviews import Review as ReviewModel
from app.models.users import User as UserModel
from app.schemas import Review, ReviewCreate


router = APIRouter(
    prefix="/reviews",
    tags=["reviews"],
)


@router.get("/", response_model=list[Review])
async def get_all_reviews(db: AsyncSession = Depends(get_async_db)):
    """
    Возвращает список всех активных отзывов.
    """
    stmt = select(ReviewModel).where(ReviewModel.is_active == True)  # noqa: E712
    reviews = (await db.scalars(stmt)).all()
    return reviews


@router.post("/", response_model=Review, status_code=status.HTTP_201_CREATED)
async def create_review(
    review: ReviewCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_buyer),
):
    """
    Создаёт новый отзыв и пересчитывает рейтинг товара.
    """
    product = (await db.scalars(
        select(ProductModel).where(
            ProductModel.id == review.product_id,
            ProductModel.is_active == True,  # noqa: E712
        )
    )).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found or inactive")

    existing_stmt = select(ReviewModel).where(
        ReviewModel.user_id == current_user.id,
        ReviewModel.product_id == review.product_id,
    )
    existing_review = (await db.scalars(existing_stmt)).first()
    if existing_review:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already reviewed this product",
        )

    db_review = ReviewModel(
        user_id=current_user.id,
        product_id=review.product_id,
        comment=review.comment,
        grade=review.grade,
    )
    db.add(db_review)
    await db.commit()
    await db.refresh(db_review)

    avg_stmt = select(func.avg(ReviewModel.grade)).where(
        ReviewModel.product_id == review.product_id,
        ReviewModel.is_active == True,  # noqa: E712
    )
    avg_rating = (await db.scalars(avg_stmt)).first() or 0
    await db.execute(
        text("UPDATE products SET rating = :rating WHERE id = :id"),
        {"rating": avg_rating, "id": review.product_id},
    )
    await db.commit()

    return db_review


@router.delete("/{review_id}")
async def delete_review(
    review_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Мягкое удаление отзыва. Доступ: автор отзыва или admin.
    """
    review_stmt = select(ReviewModel).where(
        ReviewModel.id == review_id,
        ReviewModel.is_active == True,  # noqa: E712
    )
    review = (await db.scalars(review_stmt)).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found or inactive",
        )

    if review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own review or be admin",
        )

    review.is_active = False
    db.add(review)
    await db.commit()

    avg_stmt = select(func.avg(ReviewModel.grade)).where(
        ReviewModel.product_id == review.product_id,
        ReviewModel.is_active == True,  # noqa: E712
    )
    avg_rating = (await db.scalars(avg_stmt)).first() or 0
    await db.execute(
        text("UPDATE products SET rating = :rating WHERE id = :id"),
        {"rating": avg_rating, "id": review.product_id},
    )
    await db.commit()

    return {"message": "Review deleted"}
