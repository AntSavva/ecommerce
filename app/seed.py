import argparse
import asyncio
from decimal import Decimal

from sqlalchemy import delete, select, func

from app.auth import hash_password
from app.database import async_session_maker
from app.models.categories import Category
from app.models.products import Product
from app.models.reviews import Review
from app.models.users import User


IPHONE_PRODUCTS = [
    ("iPhone 15 Pro Max", "Flagship smartphone with A17 Pro chip and titanium design", "105000", "string", 5),
    ("iPhone 15 Pro", "Powerful smartphone with advanced camera system", "95000", "string", 8),
    ("iPhone 15", "Standard model with Dynamic Island and USB-C", "75000", "string", 12),
    ("iPhone 15 Plus", "Larger display with all-day battery life", "85000", "string", 10),
    ("iPhone 14 Pro", "Pro model with A16 Bionic and Always-On display", "80000", "string", 6),
    ("iPhone 14", "Reliable smartphone with dual camera system", "65000", "string", 15),
    ("iPhone 14 Plus", "Big screen with great battery performance", "75000", "string", 7),
    ("iPhone 13 Pro", "Pro-grade camera and A15 Bionic chip", "70000", "string", 4),
    ("iPhone 13", "Balanced performance with vibrant display", "60000", "string", 20),
    ("iPhone 13 Mini", "Compact design with powerful performance", "55000", "string", 10),
    ("iPhone 12 Pro Max", "Large display with pro camera features", "65000", "string", 3),
    ("iPhone 12", "Sleek design with 5G support", "50000", "string", 18),
    ("iPhone 12 Mini", "Smallest iPhone with 5G and A14 chip", "45000", "string", 12),
    ("iPhone SE (3rd Gen)", "Affordable iPhone with A15 Bionic", "40000", "string", 25),
    ("iPhone 11", "Dual cameras and long battery life", "45000", "string", 15),
    ("iPhone 11 Pro", "Triple camera system with Night mode", "55000", "string", 5),
    ("iPhone XR", "Colorful design with Liquid Retina display", "35000", "string", 20),
    ("iPhone XS Max", "Large OLED display with A12 Bionic", "40000", "string", 8),
    ("iPhone XS", "Premium iPhone with dual cameras", "38000", "string", 10),
    ("iPhone 8 Plus", "Classic design with wireless charging", "30000", "string", 15),
]


async def seed(reset: bool) -> None:
    async with async_session_maker() as session:
        if reset:
            await session.execute(delete(Review))
            await session.execute(delete(Product))
            await session.execute(delete(Category))
            await session.execute(delete(User))
            await session.commit()

        existing = await session.scalar(select(func.count()).select_from(Product))
        if existing and not reset:
            print("Seed skipped: products already exist. Use --reset to reseed.")
            return

        # Ensure seller id=1 exists
        seller = await session.get(User, 1)
        if seller is None:
            seller = User(
                id=1,
                email="seller1@example.com",
                hashed_password=hash_password("seller1"),
                role="seller",
                is_active=True,
            )
            session.add(seller)

        # Ensure category id=4 exists
        category = await session.get(Category, 4)
        if category is None:
            category = Category(
                id=4,
                name="Smartphones",
                is_active=True,
                parent_id=None,
            )
            session.add(category)

        await session.flush()

        products = [
            Product(
                name=name,
                description=description,
                price=Decimal(price),
                image_url=image_url,
                stock=stock,
                is_active=True,
                category_id=4,
                seller_id=1,
            )
            for name, description, price, image_url, stock in IPHONE_PRODUCTS
        ]
        session.add_all(products)
        await session.commit()
        print("Seed completed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed test data for fastapi_ecommerce.")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding.")
    args = parser.parse_args()
    asyncio.run(seed(reset=args.reset))


if __name__ == "__main__":
    main()
