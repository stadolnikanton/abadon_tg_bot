import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from db.engine import async_session, init_db
from db.models import Book, BookPart

async def seed_data():
    # Убедимся, что таблицы созданы
    await init_db()
    
    async with async_session() as session:
        async with session.begin():
            # Создаем тестовую книгу
            test_book = Book(
                title="Властелин Колец: Братство Кольца",
                author="Дж. Р. Р. Толкин"
            )
            session.add(test_book)
            # flush, чтобы SQLAlchemy заполнил test_book.id до коммита
            await session.flush() 
            
            # Добавляем к ней пару глав (частей)
            part1 = BookPart(
                book_id=test_book.id,
                part_number=1,
                file_key="tolkien/lotr_part1.mp3" # Путь, по которому файл лежал бы в MinIO
            )
            part2 = BookPart(
                book_id=test_book.id,
                part_number=2,
                file_key="tolkien/lotr_part2.mp3"
            )
            session.add_all([part1, part2])
            
        print("✅ Тестовые данные успешно добавлены в базу!")

if __name__ == "__main__":
    asyncio.run(seed_data())
