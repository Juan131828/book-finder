import math
import random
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
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            padding-left: clamp(0.85rem, 3vw, 2.5rem);
            padding-right: clamp(0.85rem, 3vw, 2.5rem);
            max-width: 1400px;
        }

        h1 {
            font-size: clamp(1.5rem, 3.2vw, 2.4rem) !important;
            line-height: 1.2 !important;
        }

        h2, h3, .stSubheader {
            font-size: clamp(1.1rem, 2.2vw, 1.5rem) !important;
        }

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

# Estado para rotar y refrescar libros
if "rotation_seed" not in st.session_state:
    st.session_state.rotation_seed = 0


@st.cache_data(ttl=900, show_spinner=False)
def cached_search(query, max_results, order_by, category, lang, seed):
    data = search_books(
        query=query,
        max_results=max_results,
        order_by=order_by,
        category=category,
        lang=lang,
    )
    if seed > 0 and len(data) > 1:
        items = list(data)
        rng = random.Random(seed)
        rng.shuffle(items)
        return items
    return data


st.title("📚 BOOK FINDER")
st.caption("Libros del momento, portadas, estadísticas y catálogo completo")

# Barra de búsqueda y botón de refrescar/rotar
col_search, col_sort, col_btn, col_refresh = st.columns([3.5, 2, 1, 1.3], gap="small")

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

with col_refresh:
    if st.button("🔄 Rotar libros", use_container_width=True):
        st.session_state.rotation_seed += 1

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
            format_func=lambda x: {
                "Todas": "Todas",
                "Business & Economics": "Negocios y Economía",
                "Self-Help": "Autoayuda",
                "Fiction": "Ficción",
                "Computers": "Tecnología e Informática",
                "Health & Fitness": "Salud y Bienestar",
                "Psychology": "Psicología",
            }.get(x, x),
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
            max_value=80,
            value=40,
            step=20,
        )
    with f4:
        st.write("")
        st.write("")
        only_with_price = st.checkbox("Solo con precio", value=False)

# Carga de resultados
try:
    with st.spinner("Cargando catálogo de libros..."):
        results = cached_search(
            query=(query or "").strip() or "bestseller",
            max_results=max_results,
            order_by=order_option,
            category=category,
            lang=lang,
            seed=st.session_state.rotation_seed,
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

    # Métricas principales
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

    # Gráfico resumen del catálogo
    st.subheader("📊 Panorama del Catálogo")
    g1, g2 = st.columns(2, gap="medium")

    with g1:
        if "category" in df.columns:
            cat_counts = (
                df["category"]
                .fillna("General")
                .astype(str)
                .value_counts()
                .head(8)
                .rename_axis("Categoría")
                .reset_index(name="Libros")
            )
            st.caption("Cantidad de libros por categoría")
            st.bar_chart(cat_counts.set_index("Categoría"), use_container_width=True)

    with g2:
        if "rating" in df.columns and df["rating"].notna().any():
            top_rated = (
                df[df["rating"].notna()][["title", "rating"]]
                .drop_duplicates(subset=["title"])
                .sort_values(by="rating", ascending=False)
                .head(8)
            )
            top_rated["Título"] = top_rated["title"].astype(str).str.slice(0, 28)
            top_rated = top_rated.rename(columns={"rating": "Calificación"})
            st.caption("Libros mejor calificados")
            st.bar_chart(
                top_rated.set_index("Título")[["Calificación"]],
                use_container_width=True,
            )
        elif "published_date" in df.columns:
            years = (
                df["published_date"]
                .astype(str)
                .str.extract(r"(\d{4})")[0]
                .dropna()
                .value_counts()
                .sort_index()
                .tail(10)
                .rename_axis("Año")
                .reset_index(name="Libros")
            )
            if not years.empty:
                st.caption("Publicaciones por año")
                st.bar_chart(years.set_index("Año"), use_container_width=True)

    st.markdown("---")

    # Sección de portadas
    st.subheader("🖼️ Resultados y Portadas")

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

    # Tabla completa en español
    st.subheader("📋 Tabla Completa")

    column_map = {
        "title": "Título",
        "author": "Autor",
        "category": "Categoría",
        "published_date": "Fecha de publicación",
        "price_usd": "Precio (USD)",
        "rating": "Calificación",
        "reviews": "Reseñas",
        "isbn13": "ISBN-13",
    }

    available_cols = [c for c in column_map if c in df.columns]
    df_es = df[available_cols].rename(columns=column_map).copy()

    if "Precio (USD)" in df_es.columns:
        df_es["Precio (USD)"] = df_es["Precio (USD)"].apply(
            lambda x: f"${float(x):.2f}" if pd.notna(x) else "No disponible"
        )

    if "Calificación" in df_es.columns:
        df_es["Calificación"] = df_es["Calificación"].apply(
            lambda x: f"{float(x):.1f} ⭐" if pd.notna(x) else "Sin calificación"
        )

    if "Reseñas" in df_es.columns:
        df_es["Reseñas"] = df_es["Reseñas"].fillna(0).astype(int)

    if "ISBN-13" in df_es.columns:
        df_es["ISBN-13"] = df_es["ISBN-13"].replace("", "N/D").fillna("N/D")

    st.dataframe(df_es, use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("BOOK FINDER | Fuente bibliográfica: Google Books y Open Library")
