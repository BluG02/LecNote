from datetime import datetime
from sqlalchemy import (
    String, Integer, Text, DateTime, ForeignKey, JSON
)
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Lecture(Base):
    __tablename__ = "lectures"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(255))
    audio_url: Mapped[str] = mapped_column(String(500), default="")
    pdf_url: Mapped[str] = mapped_column(String(500), default="")
    source_lang: Mapped[str] = mapped_column(String(8), default="ko")
    output_lang: Mapped[str] = mapped_column(String(8), default="ko")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    error_msg: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes = relationship("Note", cascade="all, delete-orphan")
    questions = relationship("Question", cascade="all, delete-orphan")


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id"))
    section_index: Mapped[int] = mapped_column(Integer)
    section_title: Mapped[str] = mapped_column(String(255), default="")
    slide_text: Mapped[str] = mapped_column(MEDIUMTEXT, default="")
    slide_image_key: Mapped[str] = mapped_column(String(500), default="")
    memo: Mapped[str | None] = mapped_column(MEDIUMTEXT, nullable=True)
    transcript: Mapped[str] = mapped_column(MEDIUMTEXT, default="")
    summary: Mapped[str] = mapped_column(MEDIUMTEXT, default="")


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lecture_id: Mapped[int] = mapped_column(ForeignKey("lectures.id"))
    question: Mapped[str] = mapped_column(Text)
    options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str] = mapped_column(Text)
