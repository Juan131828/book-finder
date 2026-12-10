import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://www.googleapis.com/books/v1/volumes"


def _get_api_key() -> str:
    key = (os.getenv("GOOGLE_BOOKS_API_KEY") or "").strip()
    if key:
        return key
    try:
        import streamlit as st
        return str(st.secrets.get("GOOGLE_BOOKS_API_KEY", "")).strip()
    except Exception:
        return ""


def _parse_price_usd(sale_info: dict):
    for field in ("listPrice", "retailPrice"):
        data = sale_info.get(field)
        if isinstance(data, dict) and data.get("amount") is not None:
            return round(float(data["amount"]), 2)
    return None


def _extract_isbn13(identifiers: list) -> str:
    for item in identifiers or []:
        if item.get("type") == "ISBN_13":
            return str(item.get("identifier", ""))
    for item in identifiers or []:
        if item.get("type") == "ISBN_10":
            return str(item.get("identifier", ""))
    return ""


def _fetch_volumes(params: dict) -> dict:
    response = requests.get(API_URL, params=params, timeout=15)
    response.raise_for_status()
    return response.json()


def search_books(
    query: str = "bestseller",
    max_results: int = 40,
    order_by: str = "newest",
    category: str = "Todas",
    lang: str = "Todos",
) -> list[dict]:
    api_key = _get_api_key()
    clean_query = (query or "bestseller").strip() or "bestseller"
    q_parts = [clean_query]

    if category and category != "Todas":
        q_parts.append(f'subject:"{category}"')

    base_params = {
        "q": "+".join(q_parts),
        "maxResults": min(max(int(max_results), 1), 40),
        "orderBy": order_by if order_by in ("newest", "relevance") else "relevance",
    }

    if lang and lang != "Todos":
        base_params["langRestrict"] = lang

    payload = None
    last_error = None

    # 1. Intento con API key si existe
    if api_key:
        try:
            payload = _fetch_volumes({**base_params, "key": api_key})
        except requests.HTTPError as exc:
            last_error = exc
            if exc.response is None or exc.response.status_code != 403:
                raise

    # 2. Si no hay key o hubo 403 con la key, intenta sin key
    if payload is None:
        try:
            payload = _fetch_volumes(base_params)
        except requests.HTTPError as exc:
            last_error = exc
            if exc.response is None or exc.response.status_code != 403:
                raise

    # 3. Si aún da 403 (por ejemplo con orderBy=newest o filtros), intenta consulta limpia sin key
    if payload is None:
        fallback_params = {
            "q": clean_query,
            "maxResults": min(max(int(max_results), 1), 20),
        }
        try:
            payload = _fetch_volumes(fallback_params)
        except Exception:
            if last_error is not None:
                raise last_error
            raise

    books = []
    for item in payload.get("items", []):
        info = item.get("volumeInfo", {})
        sale = item.get("saleInfo", {})
        images = info.get("imageLinks", {}) or {}

        cover_url = images.get("thumbnail") or images.get("smallThumbnail") or ""
        if cover_url.startswith("http://"):
            cover_url = "https://" + cover_url[len("http://"):]

        authors = info.get("authors") or ["Desconocido"]
        categories = info.get("categories") or [
            category if category != "Todas" else "General"
        ]

        books.append(
            {
                "title": info.get("title", "Sin título"),
                "author": ", ".join(authors),
                "category": categories[0],
                "published_date": info.get("publishedDate", "N/A"),
                "price_usd": _parse_price_usd(sale),
                "rating": info.get("averageRating"),
                "reviews": info.get("ratingsCount", 0),
                "isbn13": _extract_isbn13(info.get("industryIdentifiers", [])),
                "image": cover_url,
                "cover_url": cover_url,
            }
        )

    return books
