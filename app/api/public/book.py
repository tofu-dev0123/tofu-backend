from fastapi import APIRouter, Depends
from app.api.deps import get_public_book_service
from app.schemas.book import PublicBookListResponse
from app.services.public.book_service import PublicBookService


router = APIRouter(prefix="/books", tags=["Book 公開書籍関連"])


@router.get("", response_model=PublicBookListResponse)
def get_books(
    service: PublicBookService = Depends(get_public_book_service),
) -> PublicBookListResponse:
    return service.get_books()
