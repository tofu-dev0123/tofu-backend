from pydantic import BaseModel, Field, field_validator
from app.common.constant import Constant
from app.schemas.tag import Tag
from app.schemas.validators import (
    empty_string_to_none,
    max_length_validator,
    validate_tags,
)


class Book(BaseModel):
    """書籍エントリスキーマ（管理用）"""

    book_id: int = Field(..., description="書籍ID")
    title: str = Field(..., description="タイトル")
    author: str | None = Field(None, description="著者")
    cover_url: str | None = Field(None, description="表紙画像URL")
    comment: str | None = Field(None, description="ひと言感想")
    is_recommended: bool = Field(..., description="おすすめフラグ")
    published: bool = Field(..., description="公開フラグ")
    sort_order: int = Field(..., description="公開ページの表示順（最近読んだ書籍・おすすめ書籍で共通）")
    tags: list[Tag] = Field(default_factory=list, description="タグの配列")


class BookListResponse(BaseModel):
    """書籍一覧取得成功レスポンススキーマ（管理用）"""

    books: list[Book] = Field(default_factory=list, description="書籍一覧")


class PublicBook(BaseModel):
    """書籍エントリスキーマ（公開用）"""

    book_id: int = Field(..., description="書籍ID")
    title: str = Field(..., description="タイトル")
    author: str | None = Field(None, description="著者")
    cover_url: str | None = Field(None, description="表紙画像URL")
    comment: str | None = Field(None, description="ひと言感想")
    is_recommended: bool = Field(..., description="おすすめフラグ")
    sort_order: int = Field(..., description="公開ページの表示順（最近読んだ書籍・おすすめ書籍で共通）")
    tags: list[Tag] = Field(default_factory=list, description="タグの配列")


class PublicBookListResponse(BaseModel):
    """公開書籍一覧取得成功レスポンススキーマ"""

    recent: list[PublicBook] = Field(
        default_factory=list, description="最近読んだ書籍（表示順の先頭 5 件）"
    )
    recommended: list[PublicBook] = Field(
        default_factory=list, description="おすすめ書籍（表示順）"
    )


class _BookRequestBase(BaseModel):
    title: str = Field(..., description="タイトル")
    author: str | None = Field(
        None, max_length=Constant.MAX_BOOK_AUTHOR_LENGTH, description="著者"
    )
    cover_url: str | None = Field(
        None, max_length=Constant.MAX_COVER_URL_LENGTH, description="表紙画像URL"
    )
    comment: str | None = Field(
        None, max_length=Constant.MAX_BOOK_COMMENT_LENGTH, description="ひと言感想"
    )
    is_recommended: bool = Field(False, description="おすすめフラグ")
    published: bool = Field(False, description="公開フラグ")
    sort_order: int = Field(
        0,
        ge=Constant.MIN_SORT_ORDER,
        description="公開ページの表示順（最近読んだ書籍・おすすめ書籍で共通）",
    )
    tags: list[str] = Field(default_factory=list, description="タグの配列")

    _empty_string_to_none = field_validator("author", "cover_url", "comment")(
        empty_string_to_none
    )
    _validate_tags = field_validator("tags")(validate_tags)
    _validate_title_length = field_validator("title")(
        max_length_validator(Constant.MAX_BOOK_TITLE_LENGTH, "book_title_too_long")
    )


class BookPostRequest(_BookRequestBase):
    """書籍作成リクエストスキーマ"""


class BookPutRequest(_BookRequestBase):
    """書籍更新リクエストスキーマ"""


class BookResponse(BaseModel):
    """書籍作成(更新)成功レスポンススキーマ"""

    message: str = Field(..., description="メッセージ")
    book_id: int = Field(..., description="書籍ID")


class BookDeleteResponse(BaseModel):
    """書籍削除成功レスポンススキーマ"""

    message: str = Field(..., description="メッセージ")
