import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()


def _get_api_key() -> str:
    key = (os.getenv("GOOGLE_BOOKS_API_KEY") or "").strip()
    if key:
        return key
    try:
        import streamlit as st
        return str(st.secrets.get("GOOGLE_BOOKS_API_KEY", "")).strip()
    except Exception:
        return ""


API_KEY = _get_api_key()
API_URL = "https://www.googleapis.com/books/v1/volumes"