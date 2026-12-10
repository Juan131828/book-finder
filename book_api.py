import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://www.googleapis.com/books/v1/volumes"
OPENLIB_URL = "https://openlibrary.org/search.json"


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


def _search_openlibrary(query: str, max_results: int, category: str, lang: str) -> list[dict]:
    params = {
        "q": query,
        "limit": min(max(int(max_results), 1), 40),
    }
    if category and category != "Todas":
        params["subject"] = category
    if lang and lang != "Todos":
        params["language"] = "eng" if lang == "en" else ("spa" if lang == "es" else lang)

    response = requests.get(OPENLIB_URL, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    books = []
    for doc in data.get("docs", []):
        cover_id = doc.get("cover_i")
        cover_url = (
            f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
            if cover_id
            else ""
        )
        authors = doc.get("author_name") or ["Desconocido"]
        subjects = doc.get("subject") or [category if category != "Todas" else "General"]
        isbn_list = doc.get("isbn") or []
        isbn13 = next((x for x in isbn_list if len(str(x)) == 13), isbn_list[0] if isbn_list else "")

        books.append(
            {
                "title": doc.get("title", "Sin título"),
                "author": ", ".join(authors[:3]),
                "category": subjects[0],
                "published_date": str(doc.get("first_publish_year", "N/A")),
                "price_usd": None,
                "rating": doc.get("ratings_average"),
                "reviews": doc.get("ratings_count", 0),
                "isbn13": str(isbn13),
                "image": cover_url,
                "cover_url": cover_url,
            }
        )
    return books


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
    hit_rate_limit = False

    # 1. Intento con API key si existe
    if api_key:
        try:
            payload = _fetch_volumes({**base_params, "key": api_key})
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status == 429:
                hit_rate_limit = True
            elif status != 403:
                raise

    # 2. Intento sin API key
    if payload is None:
        try:
            payload = _fetch_volumes(base_params)
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status == 429:
                hit_rate_limit = True
            elif status != 403:
                raise

    # 3. Breve pausa y reintento sencillo si hubo 429
    if payload is None and hit_rate_limit:
        time.sleep(1.5)
        try:
            payload = _fetch_volumes({"q": clean_query, "maxResults": min(max(int(max_results), 1), 20)})
        except requests.HTTPError:
            return _search_openlibrary(clean_query, max_results, category, lang)

    if payload is None:
        return _search_openlibrary(clean_query, max_results, category, lang)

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
