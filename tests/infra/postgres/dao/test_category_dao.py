import sqlalchemy as sa

from src.di.container import UnitOfWork
from src.domain.dto.category import CategoryDTO
from src.infra.db.postgresql.public import category


async def test_create_category_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        new_category = await uow.category.create("Fantasy")

    assert isinstance(new_category, CategoryDTO)
    assert new_category.id
    assert new_category.name == "Fantasy"
    assert new_category.parent_id is None


async def test_rename_category_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        created = await uow.category.create("Old Name")

    async with uow.connection() as conn, conn.transaction():
        await uow.category.rename(created.id, "New Name")

    async with uow.connection() as conn:
        row = await conn.fetchrow(sa.select(category).where(category.c.id == created.id))
    assert row is not None
    assert row["name"] == "New Name"


async def test_change_parent_category_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        old_parent = await uow.category.create("Old Parent")
        new_parent = await uow.category.create("New Parent")
        child = await uow.category.create("Child", parent_id=old_parent.id)

    async with uow.connection() as conn, conn.transaction():
        await uow.category.change_parent(child.id, new_parent.id)

    async with uow.connection() as conn:
        children = await uow.category.get_list_by_parent_id(new_parent.id)
    assert [item.id for item in children] == [child.id]


async def test_delete_category_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        created = await uow.category.create("To Be Deleted")

    async with uow.connection() as conn, conn.transaction():
        await uow.category.delete(created.id)

    async with uow.connection() as conn:
        row = await conn.fetchrow(sa.select(category).where(category.c.id == created.id))
    assert row is None


async def test_get_list_category_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        parent = await uow.category.create("Parent")
        await uow.category.create("Child", parent_id=parent.id)

    async with uow.connection() as conn:
        categories = await uow.category.get_list()

    names = {item.name for item in categories}
    assert names == {"Parent", "Parent - Child"}


async def test_get_list_by_parent_id_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        parent = await uow.category.create("Parent")
        await uow.category.create("Root")
        await uow.category.create("Child", parent_id=parent.id)

    async with uow.connection() as conn:
        children = await uow.category.get_list_by_parent_id(parent.id)
        roots = await uow.category.get_list_by_parent_id(None)

    assert [item.name for item in children] == ["Child"]
    assert {item.name for item in roots} == {"Parent", "Root"}


async def test_get_category_tree_dao(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        root = await uow.category.create("Root")
        branch = await uow.category.create("Branch", parent_id=root.id)
        await uow.category.create("Leaf", parent_id=branch.id)

    async with uow.connection() as conn:
        categories = await uow.category.get_list()

    names = {item.name for item in categories}
    assert names == {"Root", "Root - Branch", "Root - Branch - Leaf"}
