from sqlalchemy import Column, BigInteger, ForeignKey, PrimaryKeyConstraint
from app.db.base_class import Base


class BookTag(Base):
    __tablename__ = "book_tags"

    book_id = Column(BigInteger, ForeignKey("books.book_id"), nullable=False)
    tag_id = Column(BigInteger, ForeignKey("tags.tag_id"), nullable=False)

    __table_args__ = (PrimaryKeyConstraint("book_id", "tag_id"),)
