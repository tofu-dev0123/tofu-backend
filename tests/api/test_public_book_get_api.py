from unittest.mock import patch
from app.common.constant import Constant
from app.schemas.book import PublicBook, PublicBookListResponse
from app.schemas.tag import Tag


def _public_book(
    book_id: int, is_recommended: bool = False, sort_order: int = 0
) -> PublicBook:
    return PublicBook(
        book_id=book_id,
        title="書籍",
        author="著者",
        cover_url="https://example.com/cover.png",
        comment="感想",
        is_recommended=is_recommended,
        sort_order=sort_order,
        tags=[Tag(tag_id=1, name="Python", slug="python")],
    )


# 正常系: recent・recommended を表示順のまま返し、CDN キャッシュ用ヘッダが付く
@patch("app.services.public.book_service.PublicBookService.get_books")
def test_get_public_books_success(mock_get, client):
    mock_get.return_value = PublicBookListResponse(
        recent=[_public_book(2, sort_order=0), _public_book(1, True, sort_order=1)],
        recommended=[_public_book(1, True, sort_order=1)],
    )

    response = client.get("/books")

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == Constant.PUBLIC_CACHE_CONTROL
    data = response.json()
    assert [b["book_id"] for b in data["recent"]] == [2, 1]
    assert [b["sort_order"] for b in data["recent"]] == [0, 1]
    assert [b["book_id"] for b in data["recommended"]] == [1]
    assert set(data["recent"][0].keys()) == {
        "book_id",
        "title",
        "author",
        "cover_url",
        "comment",
        "is_recommended",
        "sort_order",
        "tags",
    }
    assert data["recent"][0]["tags"][0]["name"] == "Python"
    mock_get.assert_called_once_with()


# 正常系: 公開中の書籍が 0 件
@patch("app.services.public.book_service.PublicBookService.get_books")
def test_get_public_books_empty(mock_get, client):
    mock_get.return_value = PublicBookListResponse(recent=[], recommended=[])

    response = client.get("/books")

    assert response.status_code == 200
    assert response.json() == {"recent": [], "recommended": []}
