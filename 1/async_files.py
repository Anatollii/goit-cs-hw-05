import argparse
import asyncio
import logging
import shutil
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s: %(message)s")
logger = logging.getLogger()


async def copy_file(src, dst_root, sem):
    """Копіює файл у підпапку за розширенням: <dst>/<ext>/<name>."""
    sub = (src.suffix.lower().lstrip(".") or "no")
    target = dst_root / sub / src.name
    async with sem:
        try:
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(shutil.copy2, src, target)
            logger.info("Copied: %s -> %s", src, target)
        except Exception as e:
            logger.exception("Помилка копіювання '%s': %s", src, e)


async def iter_files_recursive(root):
    """Асинхронний генератор усіх файлів у директорії root (рекурсивно)."""
    try:
        entries = await asyncio.to_thread(lambda: list(root.iterdir()))
    except Exception as e:
        logger.exception("Помилка читання директорії '%s': %s", root, e)
        return
    for entry in entries:
        if entry.is_dir():
            async for inner in iter_files_recursive(entry):
                yield inner
        elif entry.is_file():
            yield entry


async def read_folder(src_root, dst_root, workers):
    """Збирає та виконує паралельно задачі копіювання з обмеженням семафором."""
    sem = asyncio.Semaphore(max(1, workers))
    tasks = []
    async for file_path in iter_files_recursive(src_root):
        tasks.append(asyncio.create_task(copy_file(file_path, dst_root, sem)))
    if not tasks:
        logger.warning("Файли не знайдені в: %s", src_root)
    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("Готово. Скопійовано файлів: %d", len(tasks))


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("source", nargs="?", default="./source", type=Path)
    p.add_argument("output", nargs="?", default="./output",  type=Path)
    p.add_argument("--workers", type=int, default=16)
    return p.parse_args()


async def amain():
    args = parse_args()
    src = args.source
    dst = args.output
    workers = max(1, args.workers)

    if not src.exists() or not src.is_dir():
        logger.error("Стартова папка не знайдена або це не директорія: %s", src)
        return
    try:
        await asyncio.to_thread(dst.mkdir, parents=True, exist_ok=True)
    except Exception as e:
        logger.exception("Не вдалося створити цільову папку '%s': %s", dst, e)
        return

    logger.info("Старт: source=%s  output=%s  workers=%d", src, dst, workers)
    await read_folder(src, dst, workers)


def main():
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        logger.warning("Операція перервана користувачем.")


if __name__ == "__main__":
    main()
