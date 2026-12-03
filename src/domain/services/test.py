from dependency_injector.wiring import Provide, inject

from src.di.container import UnitOfWork


@inject
async def blahblah(
    uow: UnitOfWork = Provide["uow"],
) -> None:
    async with uow.connection() as conn, conn.transaction():
        await conn.execute("select 1;")
