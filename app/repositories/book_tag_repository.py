from sqlalchemy import delete
from sqlalchemy.orm import Session
from app.models.book_tag import BookTag


class BookTagRepository:

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, book_tag: BookTag) -> None:
        self.db.add(book_tag)

    def delete_book_tags(self, book_id: int) -> None:
        stmt = delete(BookTag).where(BookTag.book_id == book_id)
        self.db.execute(stmt)
