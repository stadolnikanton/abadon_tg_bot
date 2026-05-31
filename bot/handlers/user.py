from aiogram import Router, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from db.models import Book, BookPart

router = Router()
PAGE_SIZE = 5

@router.message(Command("books"))
async def cmd_books(message: types.Message, session: AsyncSession):
    await send_books_page(message, session, page=0, is_callback=False)

async def send_books_page(message: types.Message, session: AsyncSession, page: int, is_callback: bool):
    total_books = (await session.execute(select(func.count(Book.id)))).scalar()
    offset = page * PAGE_SIZE
    result = await session.execute(select(Book).order_by(Book.id).limit(PAGE_SIZE).offset(offset))
    books = result.scalars().all()

    builder = InlineKeyboardBuilder()
    for book in books:
        builder.row(types.InlineKeyboardButton(text=f"📖 {book.title}", callback_data=f"book_{book.id}"))

    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(types.InlineKeyboardButton(text="⬅️", callback_data=f"page_{page-1}"))
    pagination_buttons.append(types.InlineKeyboardButton(text=f"{page + 1}", callback_data="ignore"))
    if (offset + PAGE_SIZE) < total_books:
        pagination_buttons.append(types.InlineKeyboardButton(text="➡️", callback_data=f"page_{page+1}"))
    
    builder.row(*pagination_buttons)
    text = "📚 Список книг:" if books else "Книг пока нет."
    
    if is_callback:
        await message.edit_text(text=text, reply_markup=builder.as_markup())
    else:
        await message.answer(text=text, reply_markup=builder.as_markup())

@router.callback_query(lambda c: c.data.startswith("page_"))
async def process_pagination(callback_query: types.CallbackQuery, session: AsyncSession):
    page = int(callback_query.data.split("_")[1])
    await send_books_page(callback_query.message, session, page=page, is_callback=True)
    await callback_query.answer()

@router.callback_query(lambda c: c.data.startswith("book_"))
async def process_book_click(callback_query: types.CallbackQuery, session: AsyncSession):
    book_id = int(callback_query.data.split("_")[1])
    book = (await session.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    parts = (await session.execute(select(BookPart).where(BookPart.book_id == book_id).order_by(BookPart.part_number))).scalars().all()

    builder = InlineKeyboardBuilder()
    for part in parts:
        builder.row(types.InlineKeyboardButton(text=f"▶️ Часть {part.part_number}", callback_data=f"play_{part.id}"))
    builder.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_books"))

    description = book.description or "Без описания"
    caption = f"📖 <b>{book.title}</b>\n👤 <i>{book.author}</i>\n\n📝 {description}"
    if len(caption) > 1024:
        caption = caption[:1021] + "..."

    if book.cover_key and len(book.cover_key) > 10:
        try:
            await callback_query.message.delete()
            await callback_query.message.answer_photo(photo=book.cover_key, caption=caption, reply_markup=builder.as_markup())
        except Exception:
            await callback_query.message.answer(text=caption, reply_markup=builder.as_markup())
    else:
        await callback_query.message.edit_text(text=caption, reply_markup=builder.as_markup())
    await callback_query.answer()

@router.callback_query(lambda c: c.data == "back_to_books")
async def back_to_list(callback_query: types.CallbackQuery, session: AsyncSession):
    await callback_query.message.delete()
    await cmd_books(callback_query.message, session)

@router.callback_query(lambda c: c.data.startswith("play_"))
async def play_part(callback_query: types.CallbackQuery, session: AsyncSession):
    part_id = int(callback_query.data.split("_")[1])
    
    # Используем сессию, которая уже передана в хэндлер через middleware
    result = await session.execute(select(BookPart).where(BookPart.id == part_id))
    part = result.scalar_one_or_none()
    
    if part and part.telegram_file_id:
        await callback_query.answer(f"📤 Отправляю аудио...")
        await callback_query.message.answer_audio(
            audio=part.telegram_file_id,
            caption=f"🎧 Часть {part.part_number}"
        )
    else:
        await callback_query.answer("❌ Файл не найден или ошибка базы")
