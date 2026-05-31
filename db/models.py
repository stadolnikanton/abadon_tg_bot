from datetime import datetime
from typing import List, Optional
from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    cover_key: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    parts: Mapped[List["BookPart"]] = relationship(
        back_populates="book", cascade="all, delete-orphan", lazy="selectin"
    )

class BookPart(Base):
    __tablename__ = "book_parts"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"))
    part_number: Mapped[int] = mapped_column()
    file_key: Mapped[str] = mapped_column(String(500))
    telegram_file_id: Mapped[Optional[str]] = mapped_column(String(255))

    book: Mapped["Book"] = relationship(back_populates="parts")
