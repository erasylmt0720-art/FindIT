"""Таблицы базы данных.

users          — пользователи (роль user/admin, блокировка, подтверждение студбилетом)
categories     — категории вещей (синхронизируются с data/categories.json)
items          — объявления «потерял / нашёл»
favorites      — избранное
conversations  — диалоги между двумя пользователями (по объявлению)
messages       — сообщения чата
notifications  — уведомления (совпадения, сообщения, смена статуса)
reports        — жалобы на объявления
"""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    contact: Mapped[str] = mapped_column(String(120), default="")
    role: Mapped[str] = mapped_column(String(10), default="user")      # user / admin
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    avatar_path: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    # --- подтверждение аккаунта по фото студенческого билета ---
    # none — фото не загружено, pending — ждёт проверки, approved — подтверждён, rejected — отклонён
    verification_status: Mapped[str] = mapped_column(String(12), default="none")
    student_card_path: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    verification_note: Mapped[str] = mapped_column(String(255), default="")   # причина отказа
    card_submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    items: Mapped[list["Item"]] = relationship(back_populates="author")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)         # "keys", "phone"...
    name: Mapped[str] = mapped_column(String(60))

    items: Mapped[list["Item"]] = relationship(back_populates="category")


class Item(Base):
    """Объявление: потерял / нашёл."""
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(10))                      # lost / found
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    photo_path: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    event_date: Mapped[date] = mapped_column(Date, default=date.today)
    building_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    place: Mapped[str] = mapped_column(String(120), default="")
    extra: Mapped[str] = mapped_column(Text, default="")               # скрытые приметы (видны автору)
    control_question: Mapped[str] = mapped_column(String(200), default="")
    control_answer_hash: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/in_progress/returned
    returned_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id"), nullable=True)

    author: Mapped["User"] = relationship(back_populates="items")
    category: Mapped[Optional["Category"]] = relationship(back_populates="items")


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[Optional[int]] = mapped_column(ForeignKey("items.id"), nullable=True)
    user_a_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user_b_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    item: Mapped[Optional["Item"]] = relationship()
    user_a: Mapped["User"] = relationship(foreign_keys=[user_a_id])
    user_b: Mapped["User"] = relationship(foreign_keys=[user_b_id])


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(Text, default="")
    image_path: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))                      # match / message / status / system
    text: Mapped[str] = mapped_column(String(255))
    item_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    other_item_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    conversation_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="open")    # open / closed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    reporter: Mapped["User"] = relationship()
    item: Mapped["Item"] = relationship()
