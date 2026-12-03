import uuid

from src.domain.dto.author import AuthorDTO
from src.domain.interface.author import IAuthorDAO


class AuthorRepository(IAuthorDAO):
    def __init__(self, dao: IAuthorDAO) -> None:
        self._dao = dao

    async def create(self, name: str) -> AuthorDTO:
        return await self._dao.create(name)

    async def update_author(self, author_id: int, name: str) -> None:
        return await self._dao.update_author(author_id, name)

    async def delete_author(self, author_id: int) -> None:
        return await self._dao.delete_author(author_id)

    async def get_list_by_book_id(self, book_id: uuid.UUID | str) -> list[AuthorDTO]:
        return await self._dao.get_list_by_book_id(book_id)
