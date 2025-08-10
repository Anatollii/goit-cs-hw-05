import string
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from typing import Iterable, Tuple, Dict, List, ItemsView, Optional

import requests
import matplotlib.pyplot as plt


# ---------- Отримання тексту ----------
def get_text(url: str) -> Optional[str]:
    try:
        response = requests.get(url)
        response.raise_for_status()  # Перевірка на помилки HTTP
        return response.text
    except requests.RequestException:
        return None


# ---------- Видалення пунктуації ----------
def remove_punctuation(text: str) -> str:
    return text.translate(str.maketrans("", "", string.punctuation))


# ---------- Map / Shuffle / Reduce ----------
def map_function(word: str) -> Tuple[str, int]:
    return word, 1


def shuffle_function(mapped_values: Iterable[Tuple[str, int]]) -> ItemsView[str, List[int]]:
    shuffled: Dict[str, List[int]] = defaultdict(list)
    for key, value in mapped_values:
        shuffled[key].append(value)
    return shuffled.items()


def reduce_function(key_values: Tuple[str, List[int]]) -> Tuple[str, int]:
    key, values = key_values
    return key, sum(values)


def map_reduce(text: str, search_words: Optional[List[str]] = None) -> Dict[str, int]:
    text = text.lower()
    text = remove_punctuation(text)
    words = text.split()

    # Якщо задано список слів для пошуку, враховуємо тільки їх
    if search_words:
        search_words = [w.lower() for w in search_words]
        words = [word for word in words if word in search_words]

    # Паралельний map (16 потоків)
    with ThreadPoolExecutor(max_workers=16) as executor:
        mapped_values = list(executor.map(map_function, words))

    # Shuffle (групування)
    shuffled_values = shuffle_function(mapped_values)

    # Паралельна reduce (16 потоків)
    with ThreadPoolExecutor(max_workers=16) as executor:
        reduced_values = list(executor.map(reduce_function, shuffled_values))

    return dict(reduced_values)


# ---------- Візуалізація ----------
def visualize_top_words(freq: Dict[str, int], top_n: int = 10) -> None:
    """Показує горизонтальну гістограму топ-N слів (без стилів, без збереження у файл)."""
    if not freq:
        print("[WARN] Порожній результат — нічого візуалізувати.")
        return

    top_items = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    words = [w for w, _ in top_items][::-1]   # найбільші зверху
    counts = [c for _, c in top_items][::-1]

    plt.figure(figsize=(10, 5))
    plt.barh(words, counts)
    plt.title(f"Top {top_n} найчастіших слів")
    plt.xlabel("Частота")
    plt.ylabel("Слова")
    plt.tight_layout()
    plt.show()


# ---------- Головний блок ----------
if __name__ == '__main__':
    url = "https://gutenberg.net.au/ebooks06/0600221.txt"
    text = get_text(url)
    if text:
        search_words: List[str] = []  # напр.: ['home', 'tree', 'live']
        result = map_reduce(text, search_words=search_words)

        # Візуалізація топ-10
        visualize_top_words(result, top_n=10)
    else:
        print("Помилка: Не вдалося отримати вхідний текст.")
