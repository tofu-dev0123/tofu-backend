from collections.abc import Sequence
from datetime import datetime
from sqlalchemy import select, update, delete, exists
from sqlalchemy.orm import Session, selectinload
from app.models.book import Book


class BookRepository:

    def __init__(self, db: Session) -> None:
        self.db = db

    def exists_by_id(self, book_id: int) -> bool:
        stmt = select(exists().where(Book.book_id == book_id))
        return bool(self.db.execute(stmt).scalar())

    def find_all(self) -> Sequence[Book]:
        stmt = (
            select(Book)
            .options(selectinload(Book.tags))
            .order_by(Book.created_at.desc(), Book.book_id.desc())
        )
        return self.db.execute(stmt).scalars().all()

    def find_published_recent(self, limit: int) -> Sequence[Book]:
        stmt = (
            select(Book)
            .options(selectinload(Book.tags))
            .where(Book.published.is_(True))
            .order_by(Book.created_at.desc(), Book.book_id.desc())
            .limit(limit)
        )
        return self.db.execute(stmt).scalars().all()

    def find_published_recommended(self) -> Sequence[Book]:
        stmt = (
            select(Book)
            .options(selectinload(Book.tags))
            .where(Book.published.is_(True), Book.is_recommended.is_(True))
            .order_by(Book.sort_order.asc(), Book.book_id.asc())
        )
        return self.db.execute(stmt).scalars().all()

    def find_by_id(self, book_id: int) -> Book | None:
        stmt = (
            select(Book)
            .options(selectinload(Book.tags))
            .where(Book.book_id == book_id)
        )
        return self.db.execute(stmt).scalars().first()

    def create(self, book: Book) -> int:
        self.db.add(book)
        self.db.flush()
        return book.book_id

    def update(
        self,
        book_id: int,
        title: str,
        author: str | None,
        cover_url: str | None,
        comment: str | None,
        is_recommended: bool,
        published: bool,
        sort_order: int,
    ) -> None:
        stmt = (
            update(Book)
            .where(Book.book_id == book_id)
            .values(
                title=title,
                author=author,
                cover_url=cover_url,
                comment=comment,
                is_recommended=is_recommended,
                published=published,
                sort_order=sort_order,
                updated_at=datetime.now(),
            )
        )
        self.db.execute(stmt)

    def delete(self, book_id: int) -> None:
        stmt = delete(Book).where(Book.book_id == book_id)
        self.db.execute(stmt)
