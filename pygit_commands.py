"""
Основной модуль со всеми командами
"""
import os
import sys
from typing import Dict, Tuple, Any, Iterator
from pygit.index import read_index, write_index
from pygit.objects import Blob, Tree, Commit, \
      hash_object, CommitHistoryIterator


commands: Dict[str, Any] = {}


class command:
    """
    Класс-декоратор для регистрации команд
    """
    def __init__(self, comand_name: str) -> None:
        self.comand_name = comand_name

    def __call__(self, func: Any) -> Any:
        commands[self.comand_name] = func
        return func


@command("init")
def init() -> None:
    """
    Инициализирует ноый репозиторий
    """
    if os.path.exists(".pygit"):
        print("Репозиторий уже инициализирован!")
    else:
        path = os.getcwd()
        path_pygit = os.path.join(path, ".pygit")
        os.makedirs(path_pygit, exist_ok=True)

        path_objects = os.path.join(path_pygit, "objects")
        os.makedirs(path_objects, exist_ok=True)
        path_heads = os.path.join(path_pygit, "refs", "heads")
        os.makedirs(path_heads, exist_ok=True)

        path_HEAD = os.path.join(path_pygit, "HEAD")
        with open(path_HEAD, 'w') as file:
            file.write("ref: refs/heads/main")

        print("Репозиторий инициализирован!")


@command("add")
def add(*files: str) -> None:
    """
    Добавляет файлы в index
    """
    for file in files:
        flag = False
        if not os.path.exists(file):
            print(f"Файл {file} не найден!")
            continue

        with open(file, "rb") as f:
            data = f.read()

        blob = Blob(data)
        sha = hash_object(blob.serialize(), "blob")
        mode = oct(os.stat(file).st_mode)[2:]

        index = read_index()
        for element in index:
            if element[0] == file:
                index.remove(element)
                flag = True
                break

        index.append((file, sha, mode))
        index.sort(key=lambda x: x[0])
        write_index(index)

        if not flag:
            print(f"Добавлен файл '{file}'")
        else:
            print(f"Файл {file} уже добавлен!")
    index = read_index()
    print(index)


def generator(directory: Dict[str, Any],
              current_path: str = "") -> Iterator[Tuple[str, str, str, str]]:
    """
    Генератор для обхода всех директорий
    """
    for dir, value in directory.items():
        if type(value) is dict:
            new_path = f"{current_path}/{dir}"
            yield from generator(value, new_path)

    for file_name, value in directory.items():
        if type(value) is not dict:
            yield (current_path, file_name, value[0], value[1])


@command("write-tree")
def write_tree() -> Any:
    """
    Создает tree объекты из индекса
    и возвращает хеш корневой директории
    """
    index = read_index()
    structure: Dict[str, Any] = {}

    for path, sha, mode in index:
        parts = path.split('/')
        current_dir = structure

        for part in parts[:-1]:
            if part not in current_dir:
                current_dir[part] = {}
            current_dir = current_dir[part]
        current_dir[parts[-1]] = (sha, mode)

    list_tree = []
    current_directory = ""
    directory = []
    all_files = []

    for dir_path, file_name, sha, mode in generator(structure):
        if (current_directory == "" or dir_path == current_directory):
            directory.append((os.path.join(dir_path, file_name), sha, mode))
        else:
            list_tree.append(directory)
            directory = []
            directory.append((os.path.join(dir_path, file_name), sha, mode))
        current_directory = dir_path
        all_files.append((os.path.join(dir_path, file_name), sha, mode))

    for tree in list_tree:
        data = Tree(tree).serialize()
        hash_object(data, "tree")

    head_data = Tree(all_files).serialize()
    head_sha = hash_object(head_data, "tree")

    return head_sha


@command("commit")
def commit_message(*args: str) -> None:
    """
    Создает объект commit с сообщением,
    информацией о коммитере и хешом
    """
    message = args[1]
    head_sha = write_tree()
    author = "Egor"

    path_HEAD = os.path.join(".pygit", "HEAD")
    with open(path_HEAD, "r") as file:
        data_HEAD = file.read()

    parts = data_HEAD.split("/")
    parent_sha = parts[-1]
    parts.remove(parent_sha)

    commit = Commit(head_sha, parent_sha, author, message)
    commit_sha = hash_object(commit.serialize(), "commit")

    parts.append(commit_sha)
    data_HEAD = "/".join(parts)
    print(data_HEAD)

    with open(path_HEAD, 'w') as file:
        file.write(data_HEAD)


@command("log")
def log_simple() -> None:
    """
    Выводит информацию о всех коммитах
    """
    path_HEAD = os.path.join(".pygit", "HEAD")
    with open(path_HEAD, "r") as file:
        data_HEAD = file.read()

    parts = data_HEAD.split("/")
    sha = parts[-1]

    for info in CommitHistoryIterator(sha):
        commit_sha = info[0]
        author = info[1]
        message = info[2]
        print(f"Хеш коммита: {commit_sha}")
        print(f"Автор: {author}")
        print(f"Сообщение: {message} \n")


def main() -> None:
    """
    Функция для обработки команд
    """
    comand_name = sys.argv[1]

    if comand_name in commands:
        commands[comand_name](*sys.argv[2:])
    else:
        print(f"Команды {comand_name} не сущесвует!")
        sys.exit(1)


if __name__ == "__main__":
    main()
