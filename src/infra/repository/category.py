import uuid

from src.domain.dto.category import CategoryDTO
from src.domain.interface.category import ICategoryDAO


class CategoryRepository(ICategoryDAO):
    def __init__(self, dao: ICategoryDAO) -> None:
        self._dao = dao

    async def create(self, name: str, parent_id: int | None = None) -> CategoryDTO:
        return await self._dao.create(name, parent_id)

    async def get_list(self) -> list[CategoryDTO]:
        return await self._dao.get_list()

    async def rename(self, category_id: int, name: str) -> None:
        return await self._dao.rename(category_id, name)

    async def change_parent(self, category_id: int, parent_id: int | None) -> None:
        return await self._dao.change_parent(category_id, parent_id)

    async def delete(self, category_id: int) -> None:
        return await self._dao.delete(category_id)

    async def get_list_by_parent_id(self, parent_id: int | None) -> list[CategoryDTO]:
        return await self._dao.get_list_by_parent_id(parent_id)

    async def get_list_by_book_id(self, book_id: uuid.UUID | str) -> list[CategoryDTO]:
        return await self._dao.get_list_by_book_id(book_id)

    async def get_default_category_id(self) -> int:
        return await self._dao.get_default_category_id()
