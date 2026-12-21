import os
import time
import requests
from ddgs import DDGS
from ddgs.exceptions import DDGSException

# Более полный User-Agent, чтобы снизить риск блокировки[reference:1]
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8'
}


def search_page(search, query, page):
    """Запрашивает одну страницу результатов. При ошибке повторяет."""
    for attempt in range(3):
        try:
            # Не ограничиваем max_results на каждой странице,
            # чтобы не обрезать выдачу в некоторых версиях ddgs
            return search.images(query, page=page)
        except Exception as e:
            print(f'  Страница {page}, попытка {attempt + 1}: {e}')
            time.sleep(2)
    return []


def find_image_urls(query, count):
    """Собирает ссылки на картинки, перебирая страницы поиска."""
    search = DDGS()
    urls = []
    for page in range(1, 21):  # страницы 1..20
        results = search_page(search, query, page)
        if not results:
            break

        for res in results:
            image_url = res.get('image')
            if image_url and image_url not in urls:
                urls.append(image_url)

        print(f'Страница {page}: всего ссылок {len(urls)}')

        if len(urls) >= count:
            break
        time.sleep(1)  # пауза между запросами

    return urls[:count]


def download_image(url, path):
    """Скачивает одну картинку. Возвращает True, если получилось."""
    try:
        response = requests.get(url, timeout=10, headers=HEADERS)
        response.raise_for_status()  # проверяем HTTP-статус
    except requests.RequestException as e:
        print(f'    Ошибка загрузки {url[:60]}...: {e}')
        return False

    content_type = response.headers.get('Content-Type', '')
    # Принимаем как image/*, так и application/octet-stream
    if not (content_type.startswith('image/') or
            content_type.startswith('application/octet-stream')):
        print(f'    Пропуск (не изображение): {content_type}')
        return False

    try:
        with open(path, 'wb') as file:
            file.write(response.content)
        return True
    except OSError as e:
        print(f'    Ошибка записи файла: {e}')
        return False


def find_and_save_images(query, count=100):
    """Ищет и сохраняет изображения по заданному запросу."""
    safe_name = query.replace(' ', '_').replace('/', '_')
    dir_name = os.path.join('dirty', safe_name)
    os.makedirs(dir_name, exist_ok=True)

    print(f'\n=== Поиск: {query} ===')
    urls = find_image_urls(query, count)
    print(f'Найдено ссылок: {len(urls)}')

    saved = 0
    for url in urls:
        # Расширение определяем по Content-Type внутри download_image,
        # поэтому временно сохраняем с .jpg, а потом при желании можно переименовать.
        path = os.path.join(dir_name, f'{saved + 1:03d}.jpg')
        if download_image(url, path):
            saved += 1

    print(f'Скачано: {saved} из {len(urls)}')
    return saved


# Пример запуска для трех разных актеров
if __name__ == '__main__':
    actors = [
        'Leonardo DiCaprio',
        'Scarlett Johansson',
        'Tom Hardy'
    ]
    for actor in actors:
        find_and_save_images(actor, count=100)