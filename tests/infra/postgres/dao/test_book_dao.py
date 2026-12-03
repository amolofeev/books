import pytest
from sqlalchemy.exc import NoResultFound

from src.di.container import UnitOfWork
from src.domain.dto.book import BookDTO
from src.domain.factory.book import BookDTOFactory


async def test_create_book_dao(uow: UnitOfWork) -> None:
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)
        new_book = await uow.book.get_by_id(book.id)
    assert book == new_book


async def test_recreate_book_dao(uow: UnitOfWork) -> None:
    """A deleted book can be created again with the same id."""
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)

    async with uow.connection() as conn, conn.transaction():
        await uow.book.delete_book(book.id)

    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)
        recreated_book = await uow.book.get_by_id(book.id)
    assert book == recreated_book


async def test_update_book_dao(uow: UnitOfWork) -> None:
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)

    new_title = "Brand New Title"
    async with uow.connection() as conn, conn.transaction():
        await uow.book.update_book(book.id, title=new_title)

    async with uow.connection() as conn:
        updated_book = await uow.book.get_by_id(book.id)
    assert updated_book.title == new_title


async def test_delete_book_dao(uow: UnitOfWork) -> None:
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)

    async with uow.connection() as conn, conn.transaction():
        await uow.book.delete_book(book.id)

    async with uow.connection() as conn:
        assert await uow.book.exists(book.id) is False
        with pytest.raises(NoResultFound):
            await uow.book.get_by_id(book.id)


async def test_get_list_book_dao(uow: UnitOfWork) -> None:
    first: BookDTO = BookDTOFactory.create(title="Aaa")
    second: BookDTO = BookDTOFactory.create(title="Bbb")
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(first)
        await uow.book.create(second)

    async with uow.connection() as conn:
        books = await uow.book.get_list()
    assert [book.id for book in books] == [first.id, second.id]


async def test_get_list_by_author_dao(uow: UnitOfWork) -> None:
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)
        author_dto = await uow.author.create("Author of the book")
        await uow.m2m_author_book.create(author_dto.id, book.id)

    async with uow.connection() as conn:
        books = await uow.book.get_list_by_author_id(author_dto.id)
    assert books == [book]


async def test_get_list_by_category_dao(uow: UnitOfWork) -> None:
    book: BookDTO = BookDTOFactory.create()
    async with uow.connection() as conn, conn.transaction():
        await uow.book.create(book)
        category_dto = await uow.category.create("Category of the book")
        await uow.m2m_category_book.create(category_dto.id, book.id)

    async with uow.connection() as conn:
        books = await uow.book.get_list_by_category_id(category_dto.id)
    assert books == [book]
