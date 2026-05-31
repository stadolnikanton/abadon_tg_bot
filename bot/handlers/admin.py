from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from db.models import Book, BookPart
from bot.filters.admin import IsAdminFilter

router = Router()
router.message.filter(IsAdminFilter())

class AddBook(StatesGroup):
    waiting_for_title = State()
    waiting_for_author = State()
    waiting_for_description = State()
    waiting_for_cover = State()

class AddPart(StatesGroup):
    waiting_for_part_number = State()
    waiting_for_audio = State()

# --- ДОБАВЛЕНИЕ КНИГИ ---
@router.message(Command("addbook"))
async def start_add_book(message: types.Message, state: FSMContext):
    await message.answer("📝 Введите название новой книги:")
    await state.set_state(AddBook.waiting_for_title)

@router.message(AddBook.waiting_for_title)
async def process_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("✍️ Введите автора:")
    await state.set_state(AddBook.waiting_for_author)

@router.message(AddBook.waiting_for_author)
async def process_author(message: types.Message, state: FSMContext):
    await state.update_data(author=message.text)
    await message.answer("📖 Описание (или '-'):")
    await state.set_state(AddBook.waiting_for_description)

@router.message(AddBook.waiting_for_description)
async def process_description(message: types.Message, state: FSMContext):
    await state.update_data(description=None if message.text == "-" else message.text)
    await message.answer("🖼 Отправьте обложку (картинкой) или '-':")
    await state.set_state(AddBook.waiting_for_cover)

@router.message(AddBook.waiting_for_cover)
async def process_cover(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    cover_id = message.photo[-1].file_id if message.photo else None
    
    new_book = Book(
        title=data['title'], author=data['author'],
        description=data['description'], cover_key=cover_id
    )
    session.add(new_book)
    await session.commit()
    await message.answer(f"✅ Книга создана! ID: {new_book.id}\nАудио: /addpart {new_book.id}")
    await state.clear()

# --- ДОБАВЛЕНИЕ ЧАСТИ ---
@router.message(Command("addpart"))
async def start_add_part(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("❌ Формат: /addpart <ID_КНИГИ>")
        return
    await state.update_data(book_id=int(args[1]))
    await message.answer("🔢 Введите НОМЕР части (цифрами, например 1):")
    await state.set_state(AddPart.waiting_for_part_number)

@router.message(AddPart.waiting_for_part_number)
async def process_part_number(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("❌ Ошибка! Введите число (например, 1):")
        return
    await state.update_data(part_number=int(message.text))
    await message.answer("🎵 Отправьте аудиофайл:")
    await state.set_state(AddPart.waiting_for_audio)

@router.message(AddPart.waiting_for_audio, F.audio)
async def process_audio(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    new_part = BookPart(
        book_id=data['book_id'],
        part_number=data['part_number'],
        file_key="",
        telegram_file_id=message.audio.file_id
    )
    session.add(new_part)
    await session.commit()
    await message.answer(f"✅ Часть {data['part_number']} добавлена!")
    await state.clear()

# --- УДАЛЕНИЕ КНИГИ И ВСЕХ ЕЁ ЧАСТЕЙ ---
@router.message(Command("delbook"))
async def cmd_delete_book(message: types.Message, session: AsyncSession):
    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("❌ Формат: /delbook <ID>")
        return
    
    book_id = int(args[1])
    
    # 1. Сначала удаляем все части книги
    await session.execute(delete(BookPart).where(BookPart.book_id == book_id))
    
    # 2. Удаляем саму книгу
    result = await session.execute(delete(Book).where(Book.id == book_id))
    await session.commit()
    
    if result.rowcount > 0:
        await message.answer(f"🗑 Книга ID {book_id} и все её части удалены.")
    else:
        await message.answer("❌ Книга с таким ID не найдена.")
