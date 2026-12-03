import uuid
from abc import ABC, abstractmethod

from src.domain.dto.category import CategoryDTO


class ICategoryDAO(ABC):
    @abstractmethod
    async def create(self, name: str, parent_id: int | None = None) -> CategoryDTO: ...

    @abstractmethod
    async def get_list_by_book_id(self, book_id: uuid.UUID | str) -> list[CategoryDTO]: ...

    @abstractmethod
    async def get_list(self) -> list[CategoryDTO]: ...

    @abstractmethod
    async def rename(self, category_id: int, name: str) -> None: ...

    @abstractmethod
    async def change_parent(self, category_id: int, parent_id: int | None) -> None: ...

    @abstractmethod
    async def delete(self, category_id: int) -> None: ...

    @abstractmethod
    async def get_list_by_parent_id(self, parent_id: int | None) -> list[CategoryDTO]: ...

    @abstractmethod
    async def get_default_category_id(self) -> int: ...
