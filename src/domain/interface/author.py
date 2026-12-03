import uuid
from abc import ABC, abstractmethod

from src.domain.dto.author import AuthorDTO


class IAuthorDAO(ABC):
    @abstractmethod
    async def create(self, name: str) -> AuthorDTO: ...

    @abstractmethod
    async def update_author(self, author_id: int, name: str) -> None: ...

    @abstractmethod
    async def delete_author(self, author_id: int) -> None: ...

    @abstractmethod
    async def get_list_by_book_id(self, book_id: uuid.UUID | str) -> list[AuthorDTO]: ...
