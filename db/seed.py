import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from config.database import AsyncSessionLocal, engine
from models.course import Course
from repositories.course import CourseRepository
from utils.logger import logger
from sqlalchemy import select

async def seed_data(session: AsyncSession):
    """Seed initial free and paid courses with lesson plans."""
    # Check if DB has already been seeded to prevent duplicates
    result = await session.execute(select(Course).limit(1))
    if result.scalar_one_or_none():
        logger.info("Database already seeded. Skipping...")
        return

    repo = CourseRepository(session)

    # 1. Create Free Course
    free_course = await repo.create_course({
        "title": "C++ Basics",
        "description": "Learn the fundamentals of C++ programming language.",
        "price": 0,
        "is_free": True,
        "is_published": True
    })
    logger.info(f"Seeded free course: {free_course.title}")

    # Seed Lessons for Free Course
    free_lessons = [
        {"title": "Introduction", "content_ref": "Welcome to C++ Basics! In this lesson, we will write our first Hello World program.", "lesson_order": 1},
        {"title": "Variables", "content_ref": "Variables are container stores for data values. E.g., int, double, string, bool.", "lesson_order": 2},
        {"title": "Basic Input/Output", "content_ref": "Learn to use std::cout to display text and std::cin to read user input.", "lesson_order": 3}
    ]
    for order, l in enumerate(free_lessons, start=1):
        await repo.create_lesson({
            "course_id": free_course.id,
            "title": l["title"],
            "description": f"Learn about {l['title']}",
            "content_type": "text",
            "content_ref": l["content_ref"],
            "lesson_order": order,
            "is_published": True
        })

    # 2. Create Paid Course
    paid_course = await repo.create_course({
        "title": "Advanced C++",
        "description": "Learn advanced concepts including OOP, templates, and STL.",
        "price": 100000,
        "is_free": False,
        "is_published": True
    })
    logger.info(f"Seeded paid course: {paid_course.title}")

    # Seed Lessons for Paid Course
    paid_lessons = [
        {"title": "Advanced Introduction", "content_ref": "Welcome to Advanced C++. We will explore dynamic memory management.", "lesson_order": 1},
        {"title": "Functions", "content_ref": "Explore function overloading, inline functions, and lambda expressions.", "lesson_order": 2},
        {"title": "Classes", "content_ref": "Master object-oriented programming with C++ classes, constructors, and polymorphism.", "lesson_order": 3}
    ]
    for order, l in enumerate(paid_lessons, start=1):
        await repo.create_lesson({
            "course_id": paid_course.id,
            "title": l["title"],
            "description": f"Learn about {l['title']}",
            "content_type": "text",
            "content_ref": l["content_ref"],
            "lesson_order": order,
            "is_published": True
        })

    logger.info("Database seeding completed successfully.")

async def main():
    async with AsyncSessionLocal() as session:
        await seed_data(session)
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
