import asyncio
import hashlib
from abc import ABC, abstractmethod
from pathlib import Path


class IStorageDAO(ABC):
    @abstractmethod
    async def save_file(self, file: Path, bucket: str, key: str) -> str: ...

    @abstractmethod
    async def delete(self, key: str) -> None: ...

    @abstractmethod
    async def exists(self, key: str) -> bool: ...

    async def get_file_ext(self, file: Path) -> str:
        return file.suffix

    async def generate_hash(self, file: Path) -> str:
        return await asyncio.to_thread(self._hash_file, file)

    @staticmethod
    def _hash_file(file: Path) -> str:
        md5sum = hashlib.md5(usedforsecurity=False)
        with file.open("rb") as fp:
            while chunk := fp.read(4096):
                md5sum.update(chunk)
        return md5sum.hexdigest()
