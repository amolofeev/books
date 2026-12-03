import uuid

import msgspec
import sqlalchemy as sa

from src.domain.dto.author import AuthorDTO
from src.domain.interface.author import IAuthorDAO
from src.infra.db.postgresql.public import author, m2m_author_book
from src.vars import PGConnection


class AuthorAsyncpgSQLADAO(IAuthorDAO):
    async def create(self, name: str) -> AuthorDTO:
        conn = PGConnection.get()
        stmt = (
            sa.insert(author)
            .values(name=name)
            .returning(author)
        )
        new_row = await conn.fetchrow(stmt)
        return msgspec.convert(new_row, AuthorDTO)

    async def get_list_by_book_id(self, book_id: uuid.UUID | str) -> list[AuthorDTO]:
        conn = PGConnection.get()
        stmt = (
            sa.select(author)
            .join(m2m_author_book, m2m_author_book.c.book_id == book_id)
        )
        rows = await conn.fetch(stmt)
        return msgspec.convert(rows, list[AuthorDTO])

    async def update_author(self, author_id: int, name: str) -> None:
        conn = PGConnection.get()
        stmt = (
            sa.update(author)
            .where(author.c.id == author_id)
            .values(name=name)
        )
        await conn.execute(stmt)

    async def delete_author(self, author_id: int) -> None:
        conn = PGConnection.get()
        stmt = (
            sa.delete(author)
            .where(author.c.id == author_id)
        )
        await conn.execute(stmt)
