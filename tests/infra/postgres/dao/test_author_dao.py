import sqlalchemy as sa

from src.di.container import UnitOfWork
from src.domain.dto.author import AuthorDTO
from src.infra.db.postgresql.public import author


async def test_create_author(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        new_author = await uow.author.create("Alexander Molofeev")

    assert isinstance(new_author, AuthorDTO)
    assert new_author.id
    assert new_author.name == "Alexander Molofeev"


async def test_update_author(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        created = await uow.author.create("Old Name")

    async with uow.connection() as conn, conn.transaction():
        await uow.author.update_author(created.id, "New Name")

    async with uow.connection() as conn:
        row = await conn.fetchrow(sa.select(author).where(author.c.id == created.id))
    assert row is not None
    assert row["name"] == "New Name"


async def test_delete_author(uow: UnitOfWork) -> None:
    async with uow.connection() as conn, conn.transaction():
        created = await uow.author.create("To Be Deleted")

    async with uow.connection() as conn, conn.transaction():
        await uow.author.delete_author(created.id)

    async with uow.connection() as conn:
        row = await conn.fetchrow(sa.select(author).where(author.c.id == created.id))
    assert row is None
