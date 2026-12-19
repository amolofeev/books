import asyncio
import shutil
from pathlib import Path

from src.domain.interface.storage import IStorageDAO
from src.settings import settings


_root = Path(settings.storage.ROOT)


class FilePathStorageDAO(IStorageDAO):
    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(Path(f"{_root}/{key}").exists)

    async def save_file(self, file: Path, bucket: str, key: str) -> str:
        await asyncio.to_thread(
            shutil.copy,
            file,
            _root / bucket / key,
        )
        return f"/{bucket}/{key}"

    async def delete(self, key: str) -> None:
        if await self.exists(key):
            await asyncio.to_thread(Path(f"{_root}/{key}").unlink)
