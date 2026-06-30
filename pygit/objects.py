"""
Модуль объектов git
"""
from abc import ABC, abstractmethod
import os
import hashlib
import zlib
from typing import List, Tuple


class GitObject(ABC):
    """
    Абстрактный класс для объектов git
    """
    @abstractmethod
    def serialize(self) -> bytes:
        """Сериализует данные в формат git"""
        pass

    @abstractmethod
    def deserialize(self, data: bytes) -> None:
        """Десериализует данные из формата git"""
        pass


class Blob(GitObject):
    """
    Класс Blob объекта git
    """
    def __init__(self, data: bytes) -> None:
        self.data = data

    def serialize(self) -> bytes:
        return self.data

    def deserialize(self, data: bytes) -> None:
        self.data = data


class Tree(GitObject):
    """
    Класс Tree объекта git
    """
    def __init__(self, data: List[Tuple[str, str, str]] = []) -> None:
        self.data = data

    def serialize(self) -> bytes:
        result = []
        for path, sha, mode in self.data:
            result.append(path.encode())
            result.append(bytes.fromhex(sha))
            result.append(mode.encode())

        return b' '.join(result)

    def deserialize(self, data: bytes) -> None:
        result = []
        parts = data.split(b' ')

        i = 0
        while i < len(parts):
            path = parts[i].decode()
            sha = parts[i+1].hex()
            mode = parts[i+2].decode()
            result.append((path, sha, mode))
            i += 3

        self.data = result


class Commit(GitObject):
    """
    Класс Commit объекта git
    """
    def __init__(self, sha: str = "", parent_sha: str = "",
                 author: str = "", message: str = ""):
        self.sha = sha
        self.parent_sha = parent_sha
        self.author = author
        self.message = message

    def serialize(self) -> bytes:
        lines = [self.sha, self.parent_sha,
                 self.author, self.message]
        return ' '.join(lines).encode()

    def deserialize(self, data: bytes) -> None:
        parts = data.split(b' ')
        self.sha = parts[0].decode()
        self.parent_sha = parts[1].decode()
        self.author = parts[2].decode()
        self.message = parts[3].decode()


def hash_object(data: bytes, obj_type: str) -> str:
    """
    Принимает на вход информацию о объекте и его тип,
    возращает хеш объекта
    """
    title = f"{obj_type} {len(data)}\0".encode()
    data = title + data
    sha_1 = hashlib.sha1(data).hexdigest()
    data = zlib.compress(data)
    path = os.path.join(".pygit", "objects", sha_1[:2])
    os.makedirs(path, exist_ok=True)

    path_sha = os.path.join(path, sha_1[2:])
    with open(path_sha, "wb") as file:
        file.write(data)

    return sha_1


def read_object(sha: str) -> Tuple[bytes, str]:
    """
    Принимает на вход хеш обхекта,
    возвращает данные этого объекта и его тип
    """
    obj_path = os.path.join(".pygit", "objects", sha[:2], sha[2:])
    with open(obj_path, "rb") as f:
        data = f.read()

    data = zlib.decompress(data)
    null_position = data.find(b'\0')
    title = data[:null_position].decode()
    obj_type, size_data = title.split(' ')
    data = data[null_position + 1:]

    return (data, obj_type)


class CommitHistoryIterator:
    """Итератор для обхода истории коммитов"""

    def __init__(self, start_sha: str) -> None:
        self.current_sha = start_sha

    def __iter__(self) -> 'CommitHistoryIterator':
        return self

    def __next__(self) -> List[str]:
        """
        Возвращает информацию о коммите и переходит к предыдущему
        """
        if self.current_sha == "main":
            raise StopIteration
        data, obj_type = read_object(self.current_sha)
        parts = data.split(b' ')
        self.sha = parts[0].decode()
        self.parent_sha = parts[1].decode()
        self.author = parts[2].decode()
        self.message = parts[3].decode()

        info = [self.current_sha, self.author, self.message]
        self.current_sha = self.parent_sha

        return info
