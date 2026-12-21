from collections.abc import Sequence
from typing import Any
from sqlalchemy import ColumnElement, Row, and_, or_, select, func, case, update, exists, delete
from sqlalchemy.orm import Session, selectinload
from app.models.post import Post, PostStatus
from datetime import datetime


def _escape_like(word: str) -> str:
    return word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _keyword_condition(keyword: str | None) -> ColumnElement[bool] | None:
    """keyword を空白で区切り、各語がタイトルか本文に含まれる条件（AND）を返す"""
    if not keyword:
        return None
    words = keyword.split()
    if not words:
        return None
    conditions = []
    for word in words:
        pattern = f"%{_escape_like(word)}%"
        conditions.append(
            or_(
                Post.title.ilike(pattern, escape="\\"),
                Post.content_md.ilike(pattern, escape="\\"),
            )
        )
    return and_(*conditions)


class PostRepository:

    def __init__(self, db: Session) -> None:
        self.db = db

    def exists_by_post_id(self, post_id: int) -> bool:
        stmt = select(exists().where(Post.post_id == post_id))
        return bool(self.db.execute(stmt).scalar())

    def find_posts_by_user(
        self,
        user_id: int,
        offset: int,
        limit: int,
        keyword: str | None = None,
        status: PostStatus | None = None,
    ) -> Sequence[Post]:
        statement = select(Post).where(Post.user_id == user_id)

        # keyword がある場合だけ検索条件を追加
        keyword_condition = _keyword_condition(keyword)
        if keyword_condition is not None:
            statement = statement.where(keyword_condition)

        if status:
            statement = statement.where(Post.status == status)

        statement = (
            statement.order_by(Post.created_at.desc()).offset(offset).limit(limit)
        )

        return self.db.execute(statement).scalars().all()

    def count_posts_by_user(
        self,
        user_id: int,
        keyword: str | None = None,
        status: PostStatus | None = None,
    ) -> int:
        stmt = select(func.count(Post.post_id)).where(Post.user_id == user_id)
        keyword_condition = _keyword_condition(keyword)
        if keyword_condition is not None:
            stmt = stmt.where(keyword_condition)
        if status:
            stmt = stmt.where(Post.status == status)
        return self.db.execute(stmt).scalar() or 0

    def get_post_counts(self) -> Row[Any]:
        stmt = select(
            func.count(Post.post_id).label("total_count"),
            func.coalesce(
                func.sum(case((Post.status == PostStatus.PUBLISHED, 1), else_=0)),
                0,
            ).label("published_count"),
            func.coalesce(
                func.sum(case((Post.status == PostStatus.DRAFT, 1), else_=0)),
                0,
            ).label("draft_count"),
        )

        result = self.db.execute(stmt).one()

        return result

    def find_slugs_like(self, slug: str) -> list[str]:
        stmt = select(Post.slug).where(Post.slug.like(f"{slug}%"))
        return list(self.db.execute(stmt).scalars().all())

    def exists_by_slug(self, slug: str, exclude_post_id: int | None = None) -> bool:
        condition = Post.slug == slug
        if exclude_post_id is not None:
            condition = condition & (Post.post_id != exclude_post_id)
        stmt = select(exists().where(condition))
        return bool(self.db.execute(stmt).scalar())

    def create(self, post: Post) -> int:
        self.db.add(post)
        self.db.flush()
        return post.post_id

    def find_by_post_id(self, id: int) -> Post | None:
        stmt = select(Post).where(Post.post_id == id)
        return self.db.execute(stmt).scalars().first()

    def find_thumbnail_url_by_post_id(self, id: int) -> str | None:
        stmt = select(Post.thumbnail_url).where(Post.post_id == id)
        return self.db.execute(stmt).scalar_one_or_none()

    def update_post(
        self,
        post_id: int,
        slug: str,
        title: str,
        content_md: str,
        content_html: str,
        status: PostStatus,
        published_at: datetime | None,
        thumbnail_url: str | None,
    ) -> None:
        stmt = (
            update(Post)
            .where(Post.post_id == post_id)
            .values(
                slug=slug,
                title=title,
                content_md=content_md,
                content_html=content_html,
                status=status,
                published_at=published_at,
                thumbnail_url=thumbnail_url,
                updated_at=datetime.now(),
            )
        )
        self.db.execute(stmt)

    def update_status_and_published_at(
        self,
        post_id: int,
        status: PostStatus,
        published_at: datetime | None,
        slug: str | None = None,
    ) -> None:
        values = {
            "status": status,
            "published_at": published_at,
            "updated_at": datetime.now(),
        }
        if slug is not None:
            values["slug"] = slug

        stmt = update(Post).where(Post.post_id == post_id).values(**values)
        self.db.execute(stmt)

    def delete(self, post_id: int) -> None:
        stmt = delete(Post).where(Post.post_id == post_id)
        self.db.execute(stmt)

    def find_published_posts(
        self, offset: int, limit: int, keyword: str | None = None
    ) -> Sequence[Post]:
        statement = (
            select(Post)
            .options(selectinload(Post.tags))
            .where(Post.status == PostStatus.PUBLISHED)
        )

        keyword_condition = _keyword_condition(keyword)
        if keyword_condition is not None:
            statement = statement.where(keyword_condition)

        statement = (
            statement.order_by(Post.published_at.desc()).offset(offset).limit(limit)
        )

        return self.db.execute(statement).scalars().all()

    def find_published_slugs(self) -> list[str]:
        stmt = select(Post.slug).where(Post.status == PostStatus.PUBLISHED)
        return list(self.db.execute(stmt).scalars().all())

    def count_published_posts(self, keyword: str | None = None) -> int:
        stmt = select(func.count(Post.post_id)).where(
            Post.status == PostStatus.PUBLISHED
        )
        keyword_condition = _keyword_condition(keyword)
        if keyword_condition is not None:
            stmt = stmt.where(keyword_condition)
        return self.db.execute(stmt).scalar() or 0
