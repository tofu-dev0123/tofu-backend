from unittest.mock import patch
import pytest
from pydantic import ValidationError
from app.common.errorcode import ErrorCode
from app.common.message import Message, ErrorMessage
from app.common.constant import Constant
from app.core.validation import VALIDATION_MESSAGES
from app.schemas.book import Book, BookListResponse, BookPostRequest
from app.schemas.tag import Tag
from app.core.exceptions.application_exceptions import ApplicationError


def _book_schema(book_id=1):
    return Book(
        book_id=book_id,
        title="書籍",
        author="著者",
        cover_url="https://example.com/cover.png",
        comment="感想",
        is_recommended=True,
        published=True,
        sort_order=0,
        tags=[Tag(tag_id=1, name="Python", slug="python")],
    )


def _validation_messages(response) -> list[str]:
    assert response.status_code == 400
    data = response.json()
    assert data["error"] == ErrorCode.VALIDATION_ERROR
    return [item["message"] for item in data["details"]]


# 正常系: 書籍一覧取得
@patch("app.services.book_service.BookService.get_books")
def test_get_books_success(mock_get, client, auth_headers):
    mock_get.return_value = BookListResponse(books=[_book_schema()])

    response = client.get("/admin/books", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data["books"]) == 1
    assert data["books"][0]["published"] is True
    assert data["books"][0]["tags"][0]["name"] == "Python"


# 異常系: トークンなし（全エンドポイント）
@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/admin/books"),
        ("post", "/admin/books"),
        ("get", "/admin/books/1"),
        ("put", "/admin/books/1"),
        ("delete", "/admin/books/1"),
    ],
)
def test_books_no_token(client, method, path):
    response = client.request(method.upper(), path, json={"title": "x"})
    assert response.status_code == 401


# 正常系: 書籍作成
@patch("app.services.book_service.BookService.create_book")
def test_create_book_success(mock_create, client, auth_headers):
    mock_create.return_value = 100

    req = {
        "title": "新規",
        "author": "著者",
        "cover_url": "https://example.com/cover.png",
        "comment": "感想",
        "is_recommended": True,
        "published": True,
        "sort_order": 1,
        "tags": ["python"],
    }
    response = client.post("/admin/books", headers=auth_headers, json=req)

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == Message.BOOK_CREATE_SUCCESS
    assert data["book_id"] == 100


# 未指定の項目は既定値になる（おすすめ・公開は false、表示順は 0）
@patch("app.services.book_service.BookService.create_book")
def test_create_book_defaults(mock_create, client, auth_headers):
    mock_create.return_value = 100

    response = client.post("/admin/books", headers=auth_headers, json={"title": "新規"})

    assert response.status_code == 200
    request = mock_create.call_args.args[0]
    assert request.is_recommended is False
    assert request.published is False
    assert request.sort_order == 0
    assert request.tags == []


# バリデーションエラー: title 欠落
def test_create_book_validation_title_missing(client, auth_headers):
    response = client.post("/admin/books", headers=auth_headers, json={})

    assert ErrorMessage.BOOK_TITLE_REQUIRED in _validation_messages(response)


# バリデーションエラー: タイトルの文字数上限超過（書籍用のメッセージ）
def test_create_book_validation_title_too_long(client, auth_headers):
    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "a" * (Constant.MAX_BOOK_TITLE_LENGTH + 1)},
    )

    assert ErrorMessage.BOOK_TITLE_MAX_LENGTH in _validation_messages(response)


# タイトル超過のエラー type が書籍固有である
def test_book_title_too_long_error_type():
    with pytest.raises(ValidationError) as exc_info:
        BookPostRequest(title="a" * (Constant.MAX_BOOK_TITLE_LENGTH + 1))

    errors = exc_info.value.errors()
    assert errors[0]["loc"] == ("title",)
    assert errors[0]["type"] == "book_title_too_long"
    assert VALIDATION_MESSAGES[("title", "book_title_too_long")] == (
        ErrorMessage.BOOK_TITLE_MAX_LENGTH
    )


# 正常系: タイトルが文字数上限ちょうど
@patch("app.services.book_service.BookService.create_book")
def test_create_book_title_max_length_boundary(mock_create, client, auth_headers):
    mock_create.return_value = 100

    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "a" * Constant.MAX_BOOK_TITLE_LENGTH},
    )

    assert response.status_code == 200


# バリデーションエラー: 著者・表紙画像URL・感想の文字数上限超過
@pytest.mark.parametrize(
    "field, max_length, message",
    [
        ("author", Constant.MAX_BOOK_AUTHOR_LENGTH, ErrorMessage.BOOK_AUTHOR_MAX_LENGTH),
        ("cover_url", Constant.MAX_COVER_URL_LENGTH, ErrorMessage.COVER_URL_MAX_LENGTH),
        ("comment", Constant.MAX_BOOK_COMMENT_LENGTH, ErrorMessage.BOOK_COMMENT_MAX_LENGTH),
    ],
)
def test_create_book_validation_too_long(
    client, auth_headers, field, max_length, message
):
    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "書籍", field: "a" * (max_length + 1)},
    )

    assert message in _validation_messages(response)


# バリデーションエラー: 表示順が負
def test_create_book_validation_sort_order_negative(client, auth_headers):
    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "書籍", "sort_order": Constant.MIN_SORT_ORDER - 1},
    )

    assert ErrorMessage.SORT_ORDER_MIN in _validation_messages(response)


# バリデーションエラー: タグの個数上限超過
def test_create_book_validation_tags_too_many(client, auth_headers):
    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "新規", "tags": ["a"] * (Constant.MAX_TAGS + 1)},
    )

    assert ErrorMessage.TAGS_ARRAY_MAX_LENGTH in _validation_messages(response)


# 空文字の author / cover_url / comment は None に変換される
@patch("app.services.book_service.BookService.create_book")
def test_create_book_empty_string_to_none(mock_create, client, auth_headers):
    mock_create.return_value = 100

    response = client.post(
        "/admin/books",
        headers=auth_headers,
        json={"title": "新規", "author": "", "cover_url": "", "comment": ""},
    )

    assert response.status_code == 200
    request = mock_create.call_args.args[0]
    assert request.author is None
    assert request.cover_url is None
    assert request.comment is None


# 正常系: 書籍詳細取得
@patch("app.services.book_service.BookService.get_book")
def test_get_book_success(mock_get, client, auth_headers):
    mock_get.return_value = _book_schema(book_id=5)

    response = client.get("/admin/books/5", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["book_id"] == 5
    mock_get.assert_called_once_with(5)


# 異常系: 書籍詳細が存在しない
@patch("app.services.book_service.BookService.get_book")
def test_get_book_not_found(mock_get, client, auth_headers):
    mock_get.side_effect = ApplicationError(
        message=ErrorMessage.BOOK_NOT_EXIST, code=ErrorCode.NOT_EXIST
    )

    response = client.get("/admin/books/999", headers=auth_headers)

    assert response.status_code == 400
    data = response.json()
    assert data["error"] == ErrorCode.NOT_EXIST
    assert data["message"] == ErrorMessage.BOOK_NOT_EXIST


# バリデーションエラー: 書籍IDが下限未満
def test_get_book_validation_min_book_id(client, auth_headers):
    response = client.get(
        f"/admin/books/{Constant.MIN_BOOK_ID - 1}", headers=auth_headers
    )

    assert ErrorMessage.MIN_BOOK_ID in _validation_messages(response)


# 正常系: 書籍更新
@patch("app.services.book_service.BookService.update_book")
def test_update_book_success(mock_update, client, auth_headers):
    mock_update.return_value = None

    req = {"title": "更新", "is_recommended": True, "published": False, "tags": []}
    response = client.put("/admin/books/7", headers=auth_headers, json=req)

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == Message.BOOK_UPDATE_SUCCESS
    assert data["book_id"] == 7


# 異常系: 更新対象の書籍が存在しない
@patch("app.services.book_service.BookService.update_book")
def test_update_book_not_found(mock_update, client, auth_headers):
    mock_update.side_effect = ApplicationError(
        message=ErrorMessage.BOOK_NOT_EXIST, code=ErrorCode.NOT_EXIST
    )

    response = client.put("/admin/books/999", headers=auth_headers, json={"title": "x"})

    assert response.status_code == 400
    assert response.json()["message"] == ErrorMessage.BOOK_NOT_EXIST


# 正常系: 書籍削除
@patch("app.services.book_service.BookService.delete_book")
def test_delete_book_success(mock_delete, client, auth_headers):
    mock_delete.return_value = None

    response = client.delete("/admin/books/4", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["message"] == Message.BOOK_DELETE_SUCCESS
    mock_delete.assert_called_once_with(4)
