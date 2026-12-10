import math
import streamlit as st
import pandas as pd
from book_api import search_books

st.set_page_config(
    page_title="Book Finder",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Estilos CSS adaptables para escritorio, tablet y móvil
st.markdown(
    """
    <style>
        /* Contenedor principal cómodo en cualquier pantalla */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            padding-left: clamp(0.85rem, 3vw, 2.5rem);
            padding-right: clamp(0.85rem, 3vw, 2.5rem);
            max-width: 1400px;
        }

        /* Títulos fluidos */
        h1 {
            font-size: clamp(1.5rem, 3.2vw, 2.4rem) !important;
            line-height: 1.2 !important;
        }

        h2, h3, .stSubheader {
            font-size: clamp(1.1rem, 2.2vw, 1.5rem) !important;
        }

        /* Tarjetas visuales de libros */
        .book-card {
            border: 1px solid rgba(128, 128, 128, 0.25);
            border-radius: 12px;
            padding: 12px;
            margin-bottom: 14px;
            background: rgba(128, 128, 128, 0.05);
            height: 100%;
        }

        .book-cover-wrap {
            display: flex;
            justify-content: center;
            align-items: center;
            margin-bottom: 10px;
        }

        .book-cover-wrap img {
            width: 100%;
            max-width: 180px;
            height: 240px;
            object-fit: cover;
            border-radius: 8px;
        }

        .book-title {
            font-weight: 700;
            font-size: 0.96rem;
            line-height: 1.3;
            margin-bottom: 4px;
            word-wrap: break-word;
        }

        .book-meta {
            font-size: 0.82rem;
            opacity: 0.8;
            margin-bottom: 6px;
            word-wrap: break-word;
        }

        .book-price {
            font-weight: 700;
            font-size: 0.92rem;
            color: #2ecc71;
        }

        /* Ajustes específicos para teléfonos y pantallas pequeñas */
        @media (max-width: 768px) {
            .book-cover-wrap img {
                max-width: 140px;
                height: 195px;
            }

            .stButton > button, .stDownloadButton > button {
                width: 100%;
                min-height: 44px;
            }

            [data-testid="stMetricValue"] {
                font-size: 1.25rem !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=900, show_spinner=False)
def cached_search(query, max_results, order_by, category, lang):
    return search_books(
        query=query,
        max_results=max_results,
        order_by=order_by,
        category=category,
        lang=lang,
    )


st.title("📚 BOOK FINDER")
st.caption("Libros del momento, portadas y exploración amplia de catálogo en cualquier dispositivo")

# Barra de búsqueda adaptable (en móvil se apila sola, en escritorio queda en fila)
col_search, col_sort, col_btn = st.columns([4, 2, 1], gap="small")

with col_search:
    query = st.text_input(
        "Buscar libros",
        value="bestseller",
        placeholder="Escribe título, autor, categoría o palabra clave...",
        label_visibility="collapsed",
    )

with col_sort:
    order_option = st.selectbox(
        "Orden",
        options=["newest", "relevance"],
        format_func=lambda x: (
            "🔥 Libros del momento" if x == "newest" else "⭐ Más relevantes"
        ),
        label_visibility="collapsed",
    )

with col_btn:
    st.button("🔎 Buscar", use_container_width=True)

# Filtros opcionales plegables
with st.expander("⚙️ Filtros opcionales (categoría, idioma, cantidad y precio)", expanded=False):
    f1, f2, f3, f4 = st.columns([2, 1.5, 2, 1.5], gap="small")
    with f1:
        category = st.selectbox(
            "Categoría",
            options=[
                "Todas",
                "Business & Economics",
                "Self-Help",
                "Fiction",
                "Computers",
                "Health & Fitness",
                "Psychology",
            ],
        )
    with f2:
        lang = st.selectbox(
            "Idioma",
            options=["Todos", "en", "es"],
            format_func=lambda x: {"Todos": "Todos", "en": "Inglés", "es": "Español"}[x],
        )
    with f3:
        max_results = st.slider(
            "Cantidad a traer",
            min_value=20,
            max_value=160,
            value=80,
            step=20,
        )
    with f4:
        st.write("")
        st.write("")
        only_with_price = st.checkbox("Solo con precio", value=False)

# Carga automática de resultados
try:
    with st.spinner("Cargando catálogo de libros..."):
        results = cached_search(
            query=(query or "").strip() or "bestseller",
            max_results=max_results,
            order_by=order_option,
            category=category,
            lang=lang,
        )
except Exception as error:
    st.error(f"Error al consultar la fuente: {error}")
    results = []

df = pd.DataFrame(results)

if df.empty:
    st.info("No se encontraron libros con esos parámetros. Prueba con otra palabra clave.")
else:
    if only_with_price and "price_usd" in df.columns:
        df = df[df["price_usd"].notna()]

    # Métricas en dos filas de 2 en móvil o 4 en escritorio
    m1, m2, m3, m4 = st.columns(4, gap="small")
    m1.metric("Libros en vista", len(df))

    valid_prices = (
        df["price_usd"].dropna()
        if "price_usd" in df.columns
        else pd.Series(dtype=float)
    )
    m2.metric(
        "Precio promedio",
        f"${valid_prices.mean():.2f}" if not valid_prices.empty else "N/A",
    )

    total_reviews = (
        int(df["reviews"].fillna(0).sum()) if "reviews" in df.columns else 0
    )
    m3.metric("Total de reseñas", total_reviews)

    cover_series = df.get(
        "image", df.get("cover_url", pd.Series("", index=df.index))
    ).fillna("")
    m4.metric("Con portada", int((cover_series.str.len() > 0).sum()))

    st.markdown("---")

    # Sección inferior: portadas y libros del momento
    st.subheader("🖼️ Resultados y Portadas")

    # Selector de densidad de cuadrícula útil en tablets y pantallas grandes
    cols_per_row = st.select_slider(
        "Columnas por fila",
        options=[2, 3, 4],
        value=4,
    )

    cards_per_page = cols_per_row * 4
    total_pages = max(1, math.ceil(len(df) / cards_per_page))
    page = st.number_input(
        "Página",
        min_value=1,
        max_value=total_pages,
        value=1,
        step=1,
    )

    start_idx = (page - 1) * cards_per_page
    page_df = df.iloc[start_idx : start_idx + cards_per_page]

    rows = [
        page_df.iloc[i : i + cols_per_row]
        for i in range(0, len(page_df), cols_per_row)
    ]

    for row_df in rows:
        grid_cols = st.columns(cols_per_row, gap="medium")
        for idx, (_, book) in enumerate(row_df.iterrows()):
            with grid_cols[idx]:
                cover_img = book.get("image") or book.get("cover_url") or ""
                title = str(book.get("title", "Sin título"))
                author = str(book.get("author", "Desconocido"))
                pub_date = str(book.get("published_date", "N/A"))
                price_val = book.get("price_usd")

                cover_html = (
                    f'<div class="book-cover-wrap"><img src="{cover_img}" alt="{title}" loading="lazy"></div>'
                    if cover_img
                    else '<div class="book-meta">Sin portada disponible</div>'
                )
                price_html = (
                    f'<div class="book-price">${float(price_val):.2f} USD</div>'
                    if pd.notna(price_val)
                    else ""
                )

                st.markdown(
                    f"""
                    <div class="book-card">
                        {cover_html}
                        <div class="book-title">{title[:65]}</div>
                        <div class="book-meta">{author[:45]} · 📅 {pub_date}</div>
                        {price_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("---")

    # Tabla completa al final con scroll horizontal limpio en pantallas estrechas
    st.subheader("📋 Tabla Completa")
    table_cols = [
        c
        for c in [
            "title",
            "author",
            "category",
            "published_date",
            "price_usd",
            "rating",
            "reviews",
            "isbn13",
        ]
        if c in df.columns
    ]
    st.dataframe(df[table_cols], use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("BOOK FINDER | Fuente bibliográfica: Google Books")