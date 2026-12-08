from datetime import datetime, timedelta
from app.common.constant import Constant
from app.models.book import Book
from app.models.book_tag import BookTag
from app.repositories.book_repository import BookRepository
from app.repositories.book_tag_repository import BookTagRepository

BASE_TIME = datetime(2025, 1, 1, 12, 0, 0)


def _book(
    title: str,
    published: bool = True,
    is_recommended: bool = False,
    sort_order: int = 0,
    created_at: datetime | None = None,
) -> Book:
    book = Book(
        title=title,
        published=published,
        is_recommended=is_recommended,
        sort_order=sort_order,
    )
    if created_at is not None:
        book.created_at = created_at
    return book


def _create_published(repo: BookRepository, sort_orders: list[int]) -> list[int]:
    """公開中の書籍を 1 分ずつ新しくなるように、指定の sort_order で登録する

    戻り値は表示順（sort_order 昇順）に並べた ID
    """
    created = [
        (
            sort_order,
            repo.create(
                _book(
                    f"b{i}",
                    sort_order=sort_order,
                    created_at=BASE_TIME + timedelta(minutes=i),
                )
            ),
        )
        for i, sort_order in enumerate(sort_orders)
    ]
    return [book_id for _, book_id in sorted(created)]


def test_create_and_exists_by_id(db):
    repo = BookRepository(db)

    book_id = repo.create(_book("a"))

    assert repo.exists_by_id(book_id) is True
    assert repo.exists_by_id(book_id + 1) is False


# 登録の新しい順（同時刻は book_id 降順）で並ぶ
def test_find_all_order(db):
    repo = BookRepository(db)
    a = repo.create(_book("a", created_at=BASE_TIME))
    b = repo.create(_book("b", published=False, created_at=BASE_TIME))
    c = repo.create(_book("c", created_at=BASE_TIME + timedelta(minutes=1)))

    assert [b_.book_id for b_ in repo.find_all()] == [c, b, a]


# recent: 公開中が 0 件なら空
def test_find_published_recent_empty(db):
    repo = BookRepository(db)
    repo.create(_book("a", published=False))

    assert list(repo.find_published_recent(Constant.PUBLIC_RECENT_BOOK_LIMIT)) == []


# recent: 登録順ではなく sort_order 昇順（同じ値は book_id 昇順）で並ぶ
def test_find_published_recent_order(db):
    repo = BookRepository(db)
    a = repo.create(_book("a", sort_order=2, created_at=BASE_TIME))
    b = repo.create(
        _book("b", sort_order=0, created_at=BASE_TIME + timedelta(minutes=1))
    )
    c = repo.create(
        _book("c", sort_order=1, created_at=BASE_TIME + timedelta(minutes=3))
    )
    d = repo.create(
        _book("d", sort_order=0, created_at=BASE_TIME + timedelta(minutes=2))
    )

    result = repo.find_published_recent(Constant.PUBLIC_RECENT_BOOK_LIMIT)

    assert [x.book_id for x in result] == [b, d, c, a]


# recent: 公開中がちょうど 5 件なら全件を表示順で返す
def test_find_published_recent_exact_limit(db):
    repo = BookRepository(db)
    ids = _create_published(repo, [3, 0, 4, 1, 2])

    result = repo.find_published_recent(Constant.PUBLIC_RECENT_BOOK_LIMIT)

    assert [b.book_id for b in result] == ids


# recent: 公開中が 6 件なら表示順の先頭 5 件だけ返す（表示順が最後の書籍は最新登録でも除く）
def test_find_published_recent_over_limit(db):
    repo = BookRepository(db)
    ids = _create_published(repo, [3, 0, 4, 1, 2, 5])

    result = repo.find_published_recent(Constant.PUBLIC_RECENT_BOOK_LIMIT)

    assert [b.book_id for b in result] == ids[: Constant.PUBLIC_RECENT_BOOK_LIMIT]


# recent: 非公開は除外する（表示順が先頭の非公開も件数に数えない）
def test_find_published_recent_excludes_unpublished(db):
    repo = BookRepository(db)
    ids = _create_published(repo, [4, 1, 5, 2, 3])
    repo.create(_book("draft", published=False, sort_order=0))

    result = repo.find_published_recent(Constant.PUBLIC_RECENT_BOOK_LIMIT)

    assert [b.book_id for b in result] == ids


# recommended: おすすめが 0 件なら空
def test_find_published_recommended_empty(db):
    repo = BookRepository(db)
    repo.create(_book("a", is_recommended=False))

    assert list(repo.find_published_recommended()) == []


# recommended: 公開中のおすすめを sort_order 昇順（同順は book_id 昇順）で全件返す
def test_find_published_recommended_order(db):
    repo = BookRepository(db)
    a = repo.create(_book("a", is_recommended=True, sort_order=2))
    b = repo.create(_book("b", is_recommended=True, sort_order=0))
    c = repo.create(_book("c", is_recommended=True, sort_order=0))
    repo.create(_book("draft", published=False, is_recommended=True, sort_order=0))
    repo.create(_book("normal", is_recommended=False, sort_order=0))

    assert [x.book_id for x in repo.find_published_recommended()] == [b, c, a]


# タグ付きで取得できる（BookTagRepository で登録・削除）
def test_find_by_id_with_tags(db, make_tag):
    repo = BookRepository(db)
    tag_repo = BookTagRepository(db)
    book_id = repo.create(_book("a"))
    tag = make_tag("Python", "python")
    tag_repo.create(BookTag(book_id=book_id, tag_id=tag.tag_id))
    db.flush()
    db.expire_all()

    book = repo.find_by_id(book_id)
    assert book is not None
    assert [t.slug for t in book.tags] == ["python"]

    tag_repo.delete_book_tags(book_id)
    db.expire_all()

    book = repo.find_by_id(book_id)
    assert book is not None
    assert book.tags == []
    assert repo.find_by_id(book_id + 1) is None


def test_update(db):
    repo = BookRepository(db)
    book_id = repo.create(_book("a", published=False))

    repo.update(
        book_id, "b", "著者", "https://example.com/c.png", "感想", True, True, 2
    )
    db.expire_all()

    book = repo.find_by_id(book_id)
    assert book is not None
    assert book.title == "b"
    assert book.author == "著者"
    assert book.cover_url == "https://example.com/c.png"
    assert book.comment == "感想"
    assert book.is_recommended is True
    assert book.published is True
    assert book.sort_order == 2


def test_delete(db):
    repo = BookRepository(db)
    book_id = repo.create(_book("a"))

    repo.delete(book_id)

    assert repo.exists_by_id(book_id) is False
