import json
import re
import time
from datetime import datetime
from playwright.sync_api import sync_playwright

SELECTORES_FALLBACK = {
    "Amazon": [".a-price .a-offscreen", "#corePriceDisplay_desktop_feature_div .a-offscreen"],
    "PcComponentes": ["#pdp-price-current-integer", "[data-e2e='price-current']"],
    "MediaMarkt": ["[data-test='branded-price-whole-value']", "[data-test='product-price']"],
    "El Corte Inglés": [".price-sale", ".price._big"],
    "Carrefour": [".buybox__price", ".price--current"],
    "Fnac": [".f-priceBox-price", ".userPrice"]
}

def limpiar_precio(texto):
    if not texto:
        return None
    limpio = re.sub(r'[^\d,.]', '', str(texto))
    if ',' in limpio and '.' in limpio:
        limpio = limpio.replace('.', '').replace(',', '.')
    elif ',' in limpio:
        limpio = limpio.replace(',', '.')
    try:
        val = float(limpio)
        return val if val > 0 else None
    except ValueError:
        return None

def extraer_precio_jsonld(page):
    scripts = page.locator('script[type="application/ld+json"]').all_inner_texts()
    for s in scripts:
        try:
            data = json.loads(s)
            items = data if isinstance(data, list) else data.get('@graph', [data])
            for item in items:
                if item.get('@type') == 'Product' and 'offers' in item:
                    offers = item['offers']
                    if isinstance(offers, list):
                        offers = offers[0]
                    precio = offers.get('price') or offers.get('lowPrice')
                    if precio:
                        return float(precio)
        except Exception:
            continue
    return None

def main():
    with open('productos.json', 'r', encoding='utf-8') as f:
        productos = json.load(f)

    resultados = {
        "actualizado": datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "productos": []
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="es-ES",
            viewport={"width": 1366, "height": 768}
        )
        page = context.new_page()

        for prod in productos:
            ofertas = []
            for item in prod["urls"]:
                tienda = item["tienda"]
                url = item["url"]
                precio = None
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(2500)  # Espera carga JS dinámica

                    # 1. Intento vía Schema.org JSON-LD
                    precio = extraer_precio_jsonld(page)

                    # 2. Fallback por selectores CSS
                    if not precio and tienda in SELECTORES_FALLBACK:
                        for sel in SELECTORES_FALLBACK[tienda]:
                            if page.locator(sel).count() > 0:
                                txt = page.locator(sel).first.inner_text()
                                precio = limpiar_precio(txt)
                                if precio:
                                    break
                except Exception as e:
                    print(f"Error en {tienda} ({url}): {e}")

                ofertas.append({
                    "tienda": tienda,
                    "url": url,
                    "precio": precio
                })
                time.sleep(2)  # Pausa cortesía entre peticiones

            # Ordenar poniendo los precios válidos más baratos primero
            ofertas.sort(key=lambda x: x["precio"] if x["precio"] is not None else 999999)

            resultados["productos"].append({
                "id": prod["id"],
                "nombre": prod["nombre"],
                "ofertas": ofertas
            })

        browser.close()

    with open('precios.json', 'w', encoding='utf-8') as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
