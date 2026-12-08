import pytest
from unittest.mock import MagicMock, Mock
from app.common.constant import Constant
from app.services.public.book_service import PublicBookService
from app.schemas.tag import Tag


@pytest.fixture
def public_book_service(mock_db):
    return PublicBookService(mock_db, book_repo=MagicMock())


def _mock_book(
    book_id: int, is_recommended: bool = False, sort_order: int = 0
) -> Mock:
    tag = Mock()
    tag.tag_id = 10
    tag.name = "Python"
    tag.slug = "python"

    book = Mock()
    book.book_id = book_id
    book.title = "title"
    book.author = None
    book.cover_url = "https://example.com/cover.png"
    book.comment = None
    book.is_recommended = is_recommended
    book.published = True
    book.sort_order = sort_order
    book.tags = [tag]
    return book


# recent・recommended をそれぞれのクエリ結果の順（表示順）で返す（published は含めない）
def test_get_books_success(public_book_service):
    repo = public_book_service.book_repo
    repo.find_published_recent.return_value = [
        _mock_book(2, sort_order=0),
        _mock_book(1, sort_order=1),
    ]
    repo.find_published_recommended.return_value = [_mock_book(1, True)]

    result = public_book_service.get_books()

    assert [b.book_id for b in result.recent] == [2, 1]
    assert [b.book_id for b in result.recommended] == [1]
    assert result.recommended[0].is_recommended is True
    assert result.recent[0].tags == [Tag(tag_id=10, name="Python", slug="python")]
    assert "published" not in result.recent[0].model_dump()
    repo.find_published_recent.assert_called_once_with(
        Constant.PUBLIC_RECENT_BOOK_LIMIT
    )
    repo.find_published_recommended.assert_called_once_with()


# 公開中の書籍がない場合はどちらも空リスト
def test_get_books_empty(public_book_service):
    public_book_service.book_repo.find_published_recent.return_value = []
    public_book_service.book_repo.find_published_recommended.return_value = []

    result = public_book_service.get_books()

    assert result.recent == []
    assert result.recommended == []
