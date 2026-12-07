from fastapi import APIRouter, Depends, Path
from app.api.deps import get_book_service
from app.core.security import get_current_user
from app.common.message import Message
from app.schemas.book import (
    Book,
    BookListResponse,
    BookPostRequest,
    BookPutRequest,
    BookResponse,
    BookDeleteResponse,
)
from app.services.book_service import BookService
from app.models.user import User
from app.common.constant import Constant


router = APIRouter(prefix="/books", tags=["Book 書籍関連"])


@router.get("", response_model=BookListResponse)
async def get_books(
    service: BookService = Depends(get_book_service),
    current_user: User = Depends(get_current_user),
) -> BookListResponse:
    return service.get_books()


@router.post("", response_model=BookResponse)
async def create_book(
    request: BookPostRequest,
    service: BookService = Depends(get_book_service),
    current_user: User = Depends(get_current_user),
) -> BookResponse:
    book_id = service.create_book(request)

    return BookResponse(message=Message.BOOK_CREATE_SUCCESS, book_id=book_id)


@router.get("/{book_id}", response_model=Book)
async def get_book(
    book_id: int = Path(..., ge=Constant.MIN_BOOK_ID, description="書籍ID"),
    service: BookService = Depends(get_book_service),
    current_user: User = Depends(get_current_user),
) -> Book:
    return service.get_book(book_id)


@router.put("/{book_id}", response_model=BookResponse)
async def update_book(
    request: BookPutRequest,
    book_id: int = Path(..., ge=Constant.MIN_BOOK_ID, description="書籍ID"),
    service: BookService = Depends(get_book_service),
    current_user: User = Depends(get_current_user),
) -> BookResponse:
    service.update_book(book_id, request)

    return BookResponse(message=Message.BOOK_UPDATE_SUCCESS, book_id=book_id)


@router.delete("/{book_id}", response_model=BookDeleteResponse)
async def delete_book(
    book_id: int = Path(..., ge=Constant.MIN_BOOK_ID, description="書籍ID"),
    service: BookService = Depends(get_book_service),
    current_user: User = Depends(get_current_user),
) -> BookDeleteResponse:
    service.delete_book(book_id)

    return BookDeleteResponse(message=Message.BOOK_DELETE_SUCCESS)
