
from book_api import search_books

print("\n===== BOOK FINDER =====")
print("CONSULTANDO GOOGLE BOOKS...\n")

results = search_books("atomic habits", 10)

if results:

    print(f"Libros encontrados: {len(results)}\n")

    for book in results:

        print("-----------------------------")
        print(f"Titulo: {book['title']}")
        print(f"Autor: {book['author']}")
        print(f"Editorial: {book['publisher']}")
        print(f"ISBN: {book['isbn13']}")
        print(f"Precio: {book['price_usd']}")
        print(f"Valoracion: {book['rating']}")
        print(f"Reseñas: {book['reviews']}")

else:
    print("No se encontraron resultados.")
