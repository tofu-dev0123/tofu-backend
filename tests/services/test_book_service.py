import pytest
from unittest.mock import Mock
from app.schemas.book import BookPostRequest, BookPutRequest
from app.core.exceptions.application_exceptions import ApplicationError
from app.common.errorcode import ErrorCode
from app.common.message import ErrorMessage


def _mock_book(book_id=1, published=True):
    mock_tag = Mock()
    mock_tag.tag_id = 1
    mock_tag.name = "Python"
    mock_tag.slug = "python"

    book = Mock()
    book.book_id = book_id
    book.title = "書籍"
    book.author = "著者"
    book.cover_url = "https://example.com/cover.png"
    book.comment = "感想"
    book.is_recommended = True
    book.published = published
    book.sort_order = 0
    book.tags = [mock_tag]
    return book


# get_books: 正常系
def test_get_books_success(book_service):
    book_service.book_repo.find_all.return_value = [_mock_book()]

    result = book_service.get_books()

    assert len(result.books) == 1
    assert result.books[0].book_id == 1
    assert result.books[0].published is True
    assert result.books[0].tags[0].name == "Python"


# get_book: 正常系
def test_get_book_success(book_service):
    book_service.book_repo.find_by_id.return_value = _mock_book(book_id=5)

    result = book_service.get_book(5)

    assert result.book_id == 5
    assert result.title == "書籍"


# get_book: 存在しない場合
def test_get_book_not_exist(book_service):
    book_service.book_repo.find_by_id.return_value = None

    with pytest.raises(ApplicationError) as exc_info:
        book_service.get_book(999)

    assert exc_info.value.code == ErrorCode.NOT_EXIST
    assert exc_info.value.message == ErrorMessage.BOOK_NOT_EXIST


# create_book: 正常系（タグ登録あり）
def test_create_book_success(book_service):
    book_service.book_repo.create.return_value = 100
    book_service.tag_service.get_or_create_tag_ids.return_value = [10, 20]

    req = BookPostRequest(
        title="新規",
        author="著者",
        cover_url="https://example.com/cover.png",
        comment="感想",
        is_recommended=True,
        published=True,
        sort_order=1,
        tags=["python", "fastapi"],
    )

    result = book_service.create_book(req)

    assert result == 100
    created = book_service.book_repo.create.call_args.args[0]
    assert created.title == "新規"
    assert created.is_recommended is True
    book_service.tag_service.get_or_create_tag_ids.assert_called_once_with(
        ["python", "fastapi"]
    )
    assert book_service.book_tag_repo.create.call_count == 2
    book_service.db.commit.assert_called_once()


# update_book: 正常系
def test_update_book_success(book_service):
    book_service.book_repo.exists_by_id.return_value = True
    book_service.tag_service.get_or_create_tag_ids.return_value = [10]

    req = BookPutRequest(
        title="更新",
        author=None,
        cover_url="https://example.com/cover.png",
        comment="c",
        is_recommended=False,
        published=True,
        sort_order=2,
        tags=["python"],
    )

    result = book_service.update_book(7, req)

    assert result is None
    book_service.book_repo.update.assert_called_once_with(
        7, "更新", None, "https://example.com/cover.png", "c", False, True, 2
    )
    book_service.book_tag_repo.delete_book_tags.assert_called_once_with(7)
    assert book_service.book_tag_repo.create.call_count == 1
    book_service.db.commit.assert_called_once()


# update_book: 存在しない場合はロールバック
def test_update_book_not_exist(book_service):
    book_service.book_repo.exists_by_id.return_value = False

    with pytest.raises(ApplicationError) as exc_info:
        book_service.update_book(7, BookPutRequest(title="x"))

    assert exc_info.value.code == ErrorCode.NOT_EXIST
    assert exc_info.value.message == ErrorMessage.BOOK_NOT_EXIST
    book_service.db.rollback.assert_called_once()
    book_service.book_repo.update.assert_not_called()


# delete_book: 正常系
def test_delete_book_success(book_service):
    book_service.book_repo.exists_by_id.return_value = True

    result = book_service.delete_book(4)

    assert result is None
    book_service.book_tag_repo.delete_book_tags.assert_called_once_with(4)
    book_service.book_repo.delete.assert_called_once_with(4)
    book_service.db.commit.assert_called_once()


# delete_book: 存在しない場合はロールバック
def test_delete_book_not_exist(book_service):
    book_service.book_repo.exists_by_id.return_value = False

    with pytest.raises(ApplicationError) as exc_info:
        book_service.delete_book(4)

    assert exc_info.value.code == ErrorCode.NOT_EXIST
    book_service.db.rollback.assert_called_once()
    book_service.book_repo.delete.assert_not_called()
