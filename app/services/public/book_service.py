from sqlalchemy.orm import Session
from app.common.constant import Constant
from app.repositories.book_repository import BookRepository
from app.schemas.book import PublicBookListResponse
from app.services.mappers import to_public_book


class PublicBookService:

    def __init__(
        self,
        db: Session,
        book_repo: BookRepository | None = None,
    ) -> None:
        self.db = db
        self.book_repo = book_repo or BookRepository(db)

    """
    公開中の書籍を「最近読んだ書籍」「おすすめ書籍」に分けて取得する
    """

    def get_books(self) -> PublicBookListResponse:
        recent = self.book_repo.find_published_recent(
            Constant.PUBLIC_RECENT_BOOK_LIMIT
        )
        recommended = self.book_repo.find_published_recommended()

        return PublicBookListResponse(
            recent=[to_public_book(b) for b in recent],
            recommended=[to_public_book(b) for b in recommended],
        )
