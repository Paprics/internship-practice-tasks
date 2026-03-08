from load_django import *
from parser_app.models import Product

import json
import requests
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pprint import pprint

API_URL = "https://front-api.intertop.ua/catalogApi/getCatalogProducts"
API_URL_SEACH = 'https://front-api.intertop.ua/searchApi/getSearchResults'
SITE_URL = 'https://intertop.ua/uk-ua/product/'


def build_params(category: str, query: str, page: str) -> dict:
    categories = {
        "жінкам": {
            "gender_ua": {"1": "Жіноче", "2": "Унісекс"},
            "storePath": "women",
        },
        "чоловікам": {
            "gender_ua": {"1": "Чоловіче", "2": "Унісекс"},
            "storePath": "men",
        },
        "дівчаткам": {
            "gender_ua": {"1": "Дитяче", "2": "Для дівчаток"},
            "storePath": "girls",
        },
        "хлопчикам": {
            "gender_ua": {"1": "Дитяче", "2": "Для хлопчиків"},
            "storePath": "boys",
        },
    }

    key = category.strip().lower()

    if key not in categories:
        allowed = ", ".join(categories.keys())
        raise ValueError(
            f"Неизвестная категория: '{category}'. Допустимые категории: {allowed}"
        )

    cat = categories[key]

    payload = {
        "query": query,
        "additionalParams": {
            "page": {
                "number": page,
                "size": 48,
            },
            "sort": "rank",
            "facetFilter": {
                "gender_ua": cat["gender_ua"],
            },
        },
        "storePath": cat["storePath"],
    }

    return payload




def get_response(api_url: str, page: int, search_query: str, category: str) -> dict | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/145.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ru-RU,ru;q=0.9,uk;q=0.8,en;q=0.7",
        "Content-Type": "application/json;charset=UTF-8",
        "X-Locale": "uk-ua",
        "X-Site": "s1",
        "X-Version": "19c9f9c2381",
    }

    payload = build_params(category, search_query, page)

    params = {
        "body": json.dumps(payload, ensure_ascii=False),
        "siteId": "s1",
        "locale": "uk-ua",
        "v": "19cb91129f6"
    }

    try:
        response = requests.get(api_url, headers=headers, params=params, timeout=(5, 10))
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Ошибка запроса: {e}")
        return None


def get_code(product: dict) -> str | None:
    try:
        return product.get('sku')
    except Exception as e:
        print(f'Ошибка при получении title: {e}')
        return None


def get_title(product: dict) -> str | None:
    if not isinstance(product, dict):
        print("Неверный формат данных для продукта")
        return None
    try:
        return product.get("primaryImage", {}).get("title")
    except Exception as e:
        print(f"Ошибка при получении title: {e}")
        return None


def get_brand(product: dict) -> str | None:
    if not isinstance(product, dict):
        print("Неверный формат данных для продукта")
        return None
    try:
        return product.get('brand', {}).get("label")
    except Exception as e:
        print(f"Ошибка при получении brand: {e}")
        return None


def get_image(product: dict) -> list | None:
    if not isinstance(product, dict):
        print("Неверный формат данных для продукта")
        return None

    images = []

    try:
        primary = product.get("primaryImage")
        if isinstance(primary, dict):
            url = primary.get("largeUrl")
            if url:
                images.append(url)

        gallery = product.get("gallery")
        for item in gallery:
            if isinstance(item, dict):
                url = item.get("largeUrl")
                images.append(url)

        if not images:
            return None

        return images

    except Exception as e:
        print(f"Ошибка при получении изображений: {e}")
        return None


def get_url(product):
    try:
        slug = product.get("slug")
        if not slug:
            return None

        return f'{SITE_URL}{slug}/'

    except Exception as e:
        print(f"Ошибка при получении URL: {e}")
        return None


def get_prices(product: dict) -> tuple[None | str, None | Decimal, None | Decimal]:
    currency = None
    regular_price = None
    discount_price = None

    try:
        currency = product.get("price", {}).get("value", {}).get("currency")
    except Exception as e:
        print(f"Ошибка при получении currency: {e}")

    try:
        rp = product.get("price", {}).get("regularPrice", {}).get("amount")
        if rp is not None:
            regular_price = Decimal(rp)
    except (InvalidOperation, TypeError) as e:
        print(f"Ошибка при конвертации regular_price в Decimal: {e}")

    try:
        if product.get("price", {}).get("isDiscounted"):
            dp = product.get("price", {}).get("value", {}).get("amount")
            if dp is not None:
                discount_price = Decimal(dp)
    except (InvalidOperation, TypeError) as e:
        print(f"Ошибка при конвертации discount_price в Decimal: {e}")

    return currency, regular_price, discount_price


def get_discount(regular_price, discount_price):
    try:
        if regular_price is None or discount_price is None or regular_price == 0:
            return None, None

        regular_price = float(regular_price)
        discount_price = Decimal(discount_price)

        discount_amount = Decimal(regular_price) - discount_price
        discount_percent = (discount_amount / Decimal(regular_price)) * 100

        discount_percent = round(discount_percent, 2)
        discount_amount = discount_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        return discount_percent, discount_amount
    except Exception as e:
        print(f"Ошибка при расчёте скидки: {e}")
        return None, None


def get_product_review_count(product: dict) -> int | None:
    if not product or 'slug' not in product:
        return None

    API_URL = "https://front-api.intertop.ua/catalogApi/getProductReviews"

    payload = [{"productId": product['slug'], "page": 1, "pageSize": 4}]

    params = {
        "body": json.dumps(payload),
        "siteId": "s1",
        "locale": "uk-ua",
        "v": "19cb91129f6"
    }

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "origin": "https://intertop.ua",
        "referer": "https://intertop.ua/",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        "x-locale": "uk-ua",
        "x-site": "s1",
        "x-version": "19cb91129f6"
    }

    try:
        response = requests.get(API_URL, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        total = data.get("pagination", {}).get("totalResults", None)
        return total if total else None
    except Exception as e:
        print(f"Не удалось получить отзывы для продукта {product['slug']}: {e}")
        return None


def get_product_ratings():
    return None


def main(search_query, category, page_limit, is_discount):
    success_count = 0
    errors = []

    page = 1
    while True:
        products = get_response(API_URL_SEACH, page, search_query, category)

        if not products.get('products'):
            print(f"[INFO] По запросу '{search_query}' товары не найдены.")
            return

        total_pages = products.get("meta", {}).get("totalPages", 1)

        print(f"Страница {page} / {total_pages}")

        # with open(f"debug_page_{page}.json", "w", encoding="utf-8") as f:
        #     json.dump(products, f, ensure_ascii=False, indent=2)

        for product in products.get('products', []):
            try:

                if is_discount and not product.get("price", {}).get("isDiscounted", False):
                    continue

                currency, regular_price, discount_price = get_prices(product)
                discount_percent, discount_amount = get_discount(regular_price, discount_price)

                result_product = Product(
                    title=get_title(product),
                    code=get_code(product),
                    brand=get_brand(product),
                    images=get_image(product),
                    url=get_url(product),
                    currency=currency,
                    price_before_discount=regular_price,
                    price_with_discount=discount_price,
                    discount_percent=discount_percent,
                    discount_amount=discount_amount,

                    rating=get_product_ratings(),
                    reviews_count=get_product_review_count(product),
                )

                result_product.save()

                print(f'[DEBUG] {get_title(product)} {get_product_review_count(product)}')

                success_count += 1

            except Exception as e:
                errors.append(f"{product.get('sku')} — {e}")

        if page_limit and page >= page_limit:
            break
        if page >= total_pages:
            break

        page += 1

    if errors:
        print("[WARN] Были ошибки при сохранении некоторых продуктов:")
        for err in errors:
            print(err)

    print(f"[INFO] Все данные успешно записаны в БД - [{success_count}].")


if __name__ == "__main__":

    SEARCH_QUERY = "куртка"  # <-- Поисковая фраза
    CATEGORY = "Жінкам"  # Категория магазина. Возможные значения: Жінкам, Чоловікам, Дівчаткам, Хлопчикам
    IS_DISCOUNT = True  # <-- True / False товары со скидками

    PAGE_LIMIT = 5  # <-- 0 или False = парсить все страницы; >0 = ограничение страниц

    main(search_query=SEARCH_QUERY, category=CATEGORY, page_limit=PAGE_LIMIT, is_discount=IS_DISCOUNT)
