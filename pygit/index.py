"""
Модуль для работы с .pygit/index
"""
import os
import pickle
from typing import List, Tuple, Any


def write_index(data: List[Tuple[str, str, str]]) -> None:
    """
    Записвает записи о файлах в формете (path, sha, mode)
    в index
    """
    path_index = os.path.join(".pygit", "index")
    with open(path_index, "wb") as file:
        pickle.dump(data, file)


def read_index() -> Any:
    """
    Считает данные о файлах в формате (path, sha, mode)
    из index и возвращает список этих записей
    """
    path_index = os.path.join(".pygit", "index")
    if not os.path.exists(path_index):
        return []

    with open(path_index, "rb") as file:
        return pickle.load(file)
