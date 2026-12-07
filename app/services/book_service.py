import logging
from sqlalchemy.orm import Session
from app.repositories.book_repository import BookRepository
from app.repositories.book_tag_repository import BookTagRepository
from app.services.tag_service import TagService
from app.models.book import Book as BookModel
from app.models.book_tag import BookTag
from app.schemas.book import (
    Book,
    BookListResponse,
    BookPostRequest,
    BookPutRequest,
)
from app.common.message import ErrorMessage
from app.services.transaction import transaction
from app.services.guards import ensure_exists
from app.services.mappers import to_book

logger = logging.getLogger(__name__)


class BookService:

    def __init__(
        self,
        db: Session,
        book_repo: BookRepository | None = None,
        book_tag_repo: BookTagRepository | None = None,
        tag_service: TagService | None = None,
    ) -> None:
        self.db = db
        self.book_repo = book_repo or BookRepository(db)
        self.book_tag_repo = book_tag_repo or BookTagRepository(db)
        self.tag_service = tag_service or TagService(db)

    """
    書籍一覧を取得する（登録の新しい順）
    """

    def get_books(self) -> BookListResponse:
        books = self.book_repo.find_all()
        return BookListResponse(books=[to_book(b) for b in books])

    """
    書籍詳細を取得する
    """

    def get_book(self, book_id: int) -> Book:
        book = ensure_exists(
            self.book_repo.find_by_id(book_id),
            ErrorMessage.BOOK_NOT_EXIST,
        )

        return to_book(book)

    """
    中間テーブルにタグを登録する
    """

    def create_book_tag(self, tag_id_list: list[int], book_id: int) -> None:
        for tag_id in tag_id_list:
            self.book_tag_repo.create(BookTag(book_id=book_id, tag_id=tag_id))

    """
    書籍を作成する
    """

    def create_book(self, request: BookPostRequest) -> int:
        with transaction(self.db):
            tag_id_list = self.tag_service.get_or_create_tag_ids(request.tags)

            book = BookModel(
                title=request.title,
                author=request.author,
                cover_url=request.cover_url,
                comment=request.comment,
                is_recommended=request.is_recommended,
                published=request.published,
                sort_order=request.sort_order,
            )

            book_id = self.book_repo.create(book)

            self.create_book_tag(tag_id_list, book_id)

        logger.info("book created", extra={"book_id": book_id})

        return book_id

    """
    書籍を更新する
    """

    def update_book(self, book_id: int, request: BookPutRequest) -> None:
        with transaction(self.db):
            ensure_exists(
                self.book_repo.exists_by_id(book_id),
                ErrorMessage.BOOK_NOT_EXIST,
            )

            self.book_repo.update(
                book_id,
                request.title,
                request.author,
                request.cover_url,
                request.comment,
                request.is_recommended,
                request.published,
                request.sort_order,
            )

            # タグの更新（一旦削除して再登録）
            tag_id_list = self.tag_service.get_or_create_tag_ids(request.tags)
            self.book_tag_repo.delete_book_tags(book_id)
            self.create_book_tag(tag_id_list, book_id)

        logger.info("book updated", extra={"book_id": book_id})

    """
    書籍を削除する
    """

    def delete_book(self, book_id: int) -> None:
        with transaction(self.db):
            ensure_exists(
                self.book_repo.exists_by_id(book_id),
                ErrorMessage.BOOK_NOT_EXIST,
            )

            self.book_tag_repo.delete_book_tags(book_id)
            self.book_repo.delete(book_id)

        logger.info("book deleted", extra={"book_id": book_id})
