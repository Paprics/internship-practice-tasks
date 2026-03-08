from load_django import *
from parser_app.models import Product

import json
import requests
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

API_URL = "https://front-api.intertop.ua/catalogApi/getCatalogProducts"
SITE_URL = 'https://intertop.ua/uk-ua/product/'


def get_response(api_url: str, page: int) -> dict | None:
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

    payload = [{
        "page": page,
        "pageSize": 48,
        "sort": "rank",
        "section": "shopping",
        "block": "catalog",
        "category": "shoes",
        "subCategory": "",
        "selectedFilters": {}
    }]

    payload_search = {
        "query": "штаны",
        "additionalParams": {
            "page": {
                "number": 1,
                "size": 48
            },
            "sort": "rank",
            "facetFilter": {}
        },
        "storePath": "women"
    }

    params = {
        "body": json.dumps(payload),
        "siteId": "s1",
        "locale": "uk-ua",
        "v": "19c9f9c2381"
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


def main(page_limit: int):
    for page in range(1, page_limit + 1):
        products = get_response(API_URL, page)

        if not products:
            break

        total_pages = products.get("pagination", {}).get("totalPages", 1)

        print(f"Страница {page} / {total_pages}")

        success_count = 0
        errors = []

        for product in products.get('products', []):
            try:
                currency, regular_price, discount_price = get_prices(product)
                discount_percent, discount_amount = get_discount(regular_price, discount_price)

                result_product = Product.objects.create(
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
                    rating=None,
                    reviews_count=None
                )

                success_count += 1


            except Exception as e:
                errors.append(f"{product.get('sku')} — {e}")
                continue

        if page >= total_pages:
            print(f'Обработано: страниц {page} / ')
            break

    if errors:
        print("[WARN] Были ошибки при сохранении некоторых продуктов:")
        for err in errors:
            print(err)
    else:
        print(f"[INFO] Все данные успешно записаны в БД - [{success_count}].")


if __name__ == "__main__":
    PAGE_LIMIT = 1
    main(PAGE_LIMIT)
