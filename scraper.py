import os
import json
import re
import urllib.request
from datetime import datetime

SERPER_API_KEY = os.environ.get("SERPER_API_KEY", "")

TOP_25_TIENDAS = [
    "amazon", "el corte inglés", "carrefour", "pccomponentes", "mediamarkt",
    "fnac", "miravia", "aliexpress", "ebay", "alcampo", "eroski", "coolmod",
    "neobyte", "life informatica", "aussar", "worten", "leroy merlin",
    "ikea", "conforama", "tien21", "milar", "decathlon", "sprinter", "zalando", "ldlc"
]

def limpiar_precio(precio_str):
    if not precio_str:
        return 999999.0
    limpio = re.sub(r'[^\d,.]', '', str(precio_str))
    if ',' in limpio and '.' in limpio:
        limpio = limpio.replace('.', '').replace(',', '.')
    elif ',' in limpio:
        limpio = limpio.replace(',', '.')
    try:
        return float(limpio)
    except ValueError:
        return 999999.0

def buscar_producto(query):
    url = "https://google.serper.dev/shopping"
    payload = json.dumps({"q": query, "gl": "es", "hl": "es", "num": 40}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    ofertas = []
    for item in data.get("shopping", []):
        tienda = item.get("source", "")
        if any(t in tienda.lower() for t in TOP_25_TIENDAS):
            precio_num = limpiar_precio(item.get("price", ""))
            ofertas.append({
                "tienda": tienda,
                "titulo": item.get("title", ""),
                "precio_texto": item.get("price", ""),
                "precio_num": precio_num,
                "url": item.get("link", "")
            })

    ofertas.sort(key=lambda x: x["precio_num"])
    return ofertas[:15]  # Top 15 mejores ofertas del producto

def main():
    if not SERPER_API_KEY:
        raise ValueError("Falta el secreto SERPER_API_KEY en GitHub Actions.")

    with open("favoritos.json", "r", encoding="utf-8") as f:
        favoritos = json.load(f)

    resultado = {
        "actualizado": datetime.now().strftime("%Y-%m-%d %H:%M UTC"),
        "favoritos": []
    }

    for nombre in favoritos:
        try:
            ofertas = buscar_producto(nombre)
        except Exception as e:
            print(f"Error buscando '{nombre}': {e}")
            ofertas = []

        resultado["favoritos"].append({
            "busqueda": nombre,
            "ofertas": ofertas
        })

    with open("precios.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
