import csv
import html as html_lib
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
import requests

try:
    from zoneinfo import ZoneInfo
    TZ_CHILE = ZoneInfo("America/Santiago")
except Exception:
    TZ_CHILE = timezone(timedelta(hours=-3))

ARCHIVO_CSV = "historial_precios.csv"
WEBHOOK_SHEETS = os.environ.get("WEBHOOK_SHEETS", "")
SHEET_TOKEN = os.environ.get("SHEET_TOKEN", "")

SHOPIFY_BASE = "https://importadora1001envases.cl"
SHOPIFY_AROMAS_PAGINAS = range(1, 8)  # page=1 hasta page=7

# Ordenados por Tipo y de mayor a menor capacidad (ml / cm)
PRODUCTOS_SHOPIFY = [
    # --- 1. DIFUSORES DE AUTO (12 ml -> 10 ml -> 8 ml) ---
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "12 ml",
        "orden_tipo": 1,
        "medida": 12,
        "nombre": "Pack 720 Difusor Auto 12ml Redondo",
        "handle": "pack-720-envase-12-ml-difusor-auto-redondo-tapa-redonda",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "12 ml",
        "orden_tipo": 1,
        "medida": 12,
        "nombre": "Pack 90 Difusor Auto 10ml Rectangular",
        "handle": "pack-90-envase-12-ml-difusor-auto-rectangular-tapa-redonda",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "10 ml",
        "orden_tipo": 1,
        "medida": 10,
        "nombre": "Pack 312 Difusor Auto 10ml Cuadrado",
        "handle": "pack-312-envase-10-ml-difusor-auto-cuadrado-tapa-cuadrada-tapon",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "10 ml",
        "orden_tipo": 1,
        "medida": 10,
        "nombre": "Pack 150 Difusor Auto 10ml Redondo",
        "handle": "pack-150-envase-10-ml-difusor-auto-redondo-tapa-redonda-tapon",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "8 ml",
        "orden_tipo": 1,
        "medida": 8,
        "nombre": "Pack 160 Difusor Auto 8ml Cuadrado",
        "handle": "pack-160-envase-8-ml-difusor-auto-cuadrado-tapa-cuadrada-tapon",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Difusor Auto",
        "capacidad": "8 ml",
        "orden_tipo": 1,
        "medida": 8,
        "nombre": "Pack 104 Difusor Auto 8ml Redondo",
        "handle": "pack-104-envase-8-ml-difusor-auto-redondo-tapa-redonda-tapon",
    },

    # --- 2. DIFUSORES MIKADO (150 ml -> 100 ml -> 90 ml -> 50 ml | venta unitaria) ---
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "150 ml",
        "orden_tipo": 2,
        "medida": 150,
        "unidades": 1,
        "nombre": "Mikado 150ml Vidrio Ámbar",
        "handle": "mikado-150-ml-difusor-vidrio-ambar-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "150 ml",
        "orden_tipo": 2,
        "medida": 150,
        "unidades": 1,
        "nombre": "Mikado 150ml Vidrio Ámbar Recto",
        "handle": "copia-mikado-150-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "100 ml",
        "orden_tipo": 2,
        "medida": 100,
        "unidades": 1,
        "nombre": "Mikado 100ml Vidrio Ámbar Recto",
        "handle": "mikado-100-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "100 ml",
        "orden_tipo": 2,
        "medida": 100,
        "unidades": 1,
        "nombre": "Mikado 100ml Vidrio Transparente Recto",
        "handle": "mikado-100-ml-difusor-vidrio-transparente-recto-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "90 ml",
        "orden_tipo": 2,
        "medida": 90,
        "unidades": 1,
        "nombre": "Mikado 90ml Vidrio Ámbar",
        "handle": "mikado-90-ml-difusor-vidrio-ambar-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
        "unidades": 1,
        "nombre": "Mikado 50ml Vidrio Ámbar",
        "handle": "mikado-50-ml-difusor-vidrio-ambar-50-ml-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
        "unidades": 1,
        "nombre": "Mikado 50ml Vidrio Ámbar Recto",
        "handle": "mikado-50-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
        "unidades": 1,
        "nombre": "Mikado 50ml Vidrio Transparente",
        "handle": "mikado-50-ml-difusor-vidrio-transparente-con-tap-varillas-n",
    },

    # --- 3. BOTELLAS SPRAY (30 ml) ---
    {
        "tienda": "1001 Envases",
        "tipo": "Botella Spray",
        "capacidad": "30 ml",
        "orden_tipo": 3,
        "medida": 30,
        "nombre": "Pack 110 Botella Ámbar 30ml Spray",
        "handle": "pack-110-botella-vidrio-ambar-30-ml-con-spray-atomizador-negro-18-410",
    },

    # --- 4. VARILLAS DIFUSORAS (25 cm -> 22 cm) ---
    {
        "tienda": "1001 Envases",
        "tipo": "Varillas",
        "capacidad": "25 cm",
        "orden_tipo": 4,
        "medida": 25,
        "nombre": "Pack 180 Varilla Difusora Negra Ratán 25cm",
        "handle": "pack-180-varilla-difusora-negra-ratan-25-cm",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Varillas",
        "capacidad": "22 cm",
        "orden_tipo": 4,
        "medida": 22,
        "nombre": "Pack 240 Varilla Difusora Negra Fibra 22cm",
        "handle": "pack-240-varilla-difusora-negra-fibra-22-cm",
    },
]

SYF_BASE_DOMAIN = "https://www.thesyfstore.cl"
URL_SYF_BASE = f"{SYF_BASE_DOMAIN}/product/ac635818-base-royalblend-deluxe"
VARIANTES_SYF = [
    {
        "sku": "AC635818-5",
        "tipo": "Base RoyalBlend",
        "capacidad": "5 kg",
        "orden_tipo": 5,
        "medida": 5000,
        "gramos": 5000,
        "nombre": "Base RoyalBlend Deluxe 5kg",
    },
    {
        "sku": "AC635818",
        "tipo": "Base RoyalBlend",
        "capacidad": "850 g",
        "orden_tipo": 5,
        "medida": 850,
        "gramos": 850,
        "nombre": "Base RoyalBlend Deluxe 850g",
    },
]

AROMAS_COLLECTION_URL = f"{SYF_BASE_DOMAIN}/collection/aromatizador"
AROMAS_PAGINAS = range(1, 7)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-CL,es;q=0.9",
}


def limpiar_clp(valor):
    if valor is None or isinstance(valor, (list, dict)):
        return 0
    if isinstance(valor, (int, float)):
        return int(round(float(valor)))
    txt = str(valor).strip()
    if re.match(r"^\d+\.\d+$", txt):
        return int(round(float(txt)))
    digitos = re.sub(r"[^\d]", "", txt)
    return int(digitos) if digitos else 0


def calcular_precio_gramo(precio_clp, gramos):
    if precio_clp > 0 and gramos and gramos > 0:
        return round(precio_clp / float(gramos), 2)
    return "-"


def parsear_stock_syf(obj):
    if obj.get("stock_unlimited") is True:
        return "Sí"
    stock_val = obj.get("stock")
    if isinstance(stock_val, list):
        total = sum(
            int(s.get("stock", s.get("quantity", 0)))
            for s in stock_val
            if isinstance(s, dict) and str(s.get("stock", s.get("quantity", 0))).isdigit()
        )
        return f"Sí ({total} un.)" if total > 0 else "Sí (ver sucursal)"
    if isinstance(stock_val, (int, float)):
        return f"Sí ({int(stock_val)} un.)" if stock_val > 0 else "Agotado"
    if isinstance(stock_val, str) and stock_val.isdigit():
        return f"Sí ({int(stock_val)} un.)" if int(stock_val) > 0 else "Agotado"
    return "Sí" if obj.get("available", True) else "Agotado"


def calcular_unitario_shopify(prod, var, precio_actual, cfg):
    if precio_actual <= 0:
        return "-"

    if cfg.get("unidades") and int(cfg["unidades"]) > 0:
        return int(round(precio_actual / int(cfg["unidades"])))

    upm = var.get("unit_price_measurement") or {}
    q_val = float(upm.get("quantity_value") or 0)
    ref_val = float(upm.get("reference_value") or 1)
    if q_val > 0:
        return int(round(precio_actual / (q_val / ref_val)))

    titulo = f"{prod.get('title', '')} {var.get('title', '')}"
    m_pack = re.search(r"\bPack\s+(\d+)\b", titulo, re.IGNORECASE)
    if m_pack and int(m_pack.group(1)) > 0:
        return int(round(precio_actual / int(m_pack.group(1))))

    return precio_actual


def parsear_item_shopify(prod, cfg, idx_orden):
    variantes = prod.get("variants") or []
    if not variantes:
        return None
    var = variantes[0]
    p_actual = limpiar_clp(var.get("price"))
    p_unit = calcular_unitario_shopify(prod, var, p_actual, cfg)
    disp = "Sí" if var.get("available", True) else "Agotado"
    return {
        "tienda": cfg["tienda"],
        "tipo": cfg["tipo"],
        "capacidad": cfg["capacidad"],
        "orden_tipo": cfg["orden_tipo"],
        "orden_item": idx_orden,
        "producto": cfg["nombre"],
        "precio_actual": p_actual,
        "precio_unitario": p_unit,
        "disponible": disp,
    }


def obtener_shopify_catalogo(session):
    objetivos = {p["handle"]: (i, p) for i, p in enumerate(PRODUCTOS_SHOPIFY, start=1)}
    encontrados = {}

    for page in range(1, 5):
        if len(encontrados) == len(objetivos):
            break
        url = f"{SHOPIFY_BASE}/products.json?limit=250&page={page}"
        r = session.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", 10)))
            r = session.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()

        productos = r.json().get("products", [])
        if not productos:
            break

        for prod in productos:
            handle = prod.get("handle")
            if handle in objetivos and handle not in encontrados:
                idx, cfg = objetivos[handle]
                item = parsear_item_shopify(prod, cfg, idx)
                if item:
                    encontrados[handle] = item
        time.sleep(0.6)

    for idx, cfg in enumerate(PRODUCTOS_SHOPIFY, start=1):
        h = cfg["handle"]
        if h not in encontrados:
            try:
                r = session.get(f"{SHOPIFY_BASE}/products/{h}.json", headers=HEADERS, timeout=15)
                if r.ok and r.json().get("product"):
                    item = parsear_item_shopify(r.json()["product"], cfg, idx)
                    if item:
                        encontrados[h] = item
            except Exception:
                pass

    return [encontrados[p["handle"]] for p in PRODUCTOS_SHOPIFY if p["handle"] in encontrados]


# ============================================================
# AROMAS DE 1001 ENVASES (agrupados por olor, de mayor a menor g)
# ============================================================

PALABRAS_BLOQUEADAS_1001 = [
    "olla", "sartén", "sarten", "cacerola", "batería", "bateria", "tartera",
    "molde", "horno", "plancha", "termo", "hervidor", "jarro", "vaso",
    "copa", "taza", "plato", "cubierto", "cuchillo", "tenedor", "cuchara",
    "quemador", "hornillo", "velador", "lámpara", "lampara", "pabilo",
    "cera", "parafina", "molinillo", "bandeja", "tabla", "báscula",
    "bascula", "pesa", "pipeta", "jeringa", "embudo", "caja", "bolsa",
    "etiqueta", "cinta", "termómetro", "termometro", "jarra", "espátula",
    "espatula", "derretidor", "fundidor",
]


def es_aroma_valido_1001(prod):
    titulo = str(prod.get("title") or "").strip()
    titulo_low = titulo.lower()
    p_type = str(prod.get("product_type") or "").strip()
    tags_raw = prod.get("tags") or []
    tags_txt = " ".join(tags_raw) if isinstance(tags_raw, list) else str(tags_raw)

    texto_check = f"{titulo} {p_type} {tags_txt}".lower()

    # Bloqueo estricto de utensilios, ollas, moldes, pabilos, ceras, etc.
    for bad in PALABRAS_BLOQUEADAS_1001:
        if re.search(rf"\b{re.escape(bad)}\w*\b", titulo_low):
            return False

    # Debe ser claramente un aroma, esencia o fragancia
    tiene_keyword = bool(
        re.search(r"\b(aroma|aromas|esencia|esencias|fragancia|fragancias|aromático|aromatico|perfume)\b", texto_check)
    )
    if not tiene_keyword:
        return False

    # Evitar packs de envases vacíos que solo mencionen "para aromas" en tags/tipo
    if re.search(r"\bpack\s+\d+\b", titulo_low) and not re.search(r"\b(esencia|aroma|fragancia)\b", titulo_low):
        return False

    return True


def limpiar_nombre_olor_1001(titulo):
    txt = str(titulo or "").strip()
    # Quitar pesos/formatos tipo "500 gramos", "500 gr", "250g", "1 kg", "15 grs"
    txt = re.sub(
        r"\b\d+(?:[.,]\d+)?\s*(?:kg|kilos?|g|gr|grs|gramos?|ml|cc|lt|litros?)\b",
        "",
        txt,
        flags=re.IGNORECASE,
    )
    # Quitar prefijos genéricos manteniendo el uso si aplica o dejándolo limpio por olor
    txt = re.sub(
        r"\b(?:esencia|aroma|fragancia|aromática|aromatica|aceite esencial|para difusor|para velas|hidrosoluble|liposoluble)\b",
        "",
        txt,
        flags=re.IGNORECASE,
    )
    # Limpiar separadores sobrantes
    txt = re.sub(r"[-–—|,/()]+", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt.title() if txt else str(titulo).strip()


def detectar_gramos_aroma(texto):
    m_kg = re.search(r"(?:^|[^0-9])(\d+(?:[.,]\d+)?)\s*kg\b", texto, re.IGNORECASE)
    if m_kg:
        return int(round(float(m_kg.group(1).replace(",", ".")) * 1000))
    m_g = re.search(r"(?:^|[^0-9])(\d+(?:[.,]\d+)?)\s*(?:g|gr|grs|gramos?)\b", texto, re.IGNORECASE)
    if m_g:
        return int(round(float(m_g.group(1).replace(",", "."))))
    m_ml = re.search(r"(?:^|[^0-9])(\d+(?:[.,]\d+)?)\s*(?:ml|cc)\b", texto, re.IGNORECASE)
    if m_ml:
        return int(round(float(m_ml.group(1).replace(",", "."))))
    return None


def obtener_shopify_aromas(session):
    productos_vistos = set()
    grupos_por_olor = {}

    for page in SHOPIFY_AROMAS_PAGINAS:
        url = f"{SHOPIFY_BASE}/collections/aromas/products.json?limit=250&page={page}"
        try:
            r = session.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 429:
                time.sleep(int(r.headers.get("Retry-After", 10)))
                r = session.get(url, headers=HEADERS, timeout=20)
            r.raise_for_status()
            productos = r.json().get("products", [])
            if not productos:
                break

            for prod in productos:
                handle = prod.get("handle") or str(prod.get("id") or "")
                if not handle or handle in productos_vistos:
                    continue
                productos_vistos.add(handle)

                if not es_aroma_valido_1001(prod):
                    continue

                titulo_prod = str(prod.get("title") or "").strip()
                olor = limpiar_nombre_olor_1001(titulo_prod)
                olor_key = olor.lower()

                variantes = prod.get("variants") or []
                for var in variantes:
                    p_actual = limpiar_clp(var.get("price"))
                    if p_actual <= 0:
                        continue

                    var_title = str(var.get("title") or "").strip()
                    texto_peso = f"{var_title} {titulo_prod}"
                    gramos = detectar_gramos_aroma(texto_peso)
                    if not gramos and var.get("grams"):
                        try:
                            g_raw = int(float(var.get("grams")))
                            if g_raw > 0:
                                gramos = g_raw
                        except Exception:
                            pass

                    cap_str = (
                        f"{gramos} g"
                        if gramos
                        else (var_title if var_title.lower() != "default title" else "Estándar")
                    )
                    disp = "Sí" if var.get("available", True) else "Agotado"

                    grupos_por_olor.setdefault(olor_key, []).append({
                        "olor": olor,
                        "gramos": gramos or 0,
                        "capacidad": cap_str,
                        "precio_actual": p_actual,
                        "precio_unitario": calcular_precio_gramo(p_actual, gramos),
                        "disponible": disp,
                    })

            time.sleep(0.5)
        except Exception as e:
            print(f"[AVISO] Error leyendo página {page} de aromas 1001: {e}")

    final_items = []
    orden_seq = 1
    for olor_key in sorted(grupos_por_olor.keys()):
        variantes_olor = grupos_por_olor[olor_key]
        vistos_var = set()
        limpias = []
        for it in variantes_olor:
            clave_dup = (it["gramos"], it["capacidad"], it["precio_actual"])
            if clave_dup in vistos_var:
                continue
            vistos_var.add(clave_dup)
            limpias.append(it)

        limpias.sort(key=lambda x: (-x["gramos"], -x["precio_actual"]))

        for idx_v, it in enumerate(limpias):
            nombre_fila = (
                f"{it['olor']} - {it['capacidad']}"
                if idx_v == 0
                else f"↳ {it['olor']} - {it['capacidad']}"
            )
            final_items.append({
                "tienda": "1001 Envases",
                "tipo": "Aromas 1001",
                "capacidad": it["capacidad"],
                "orden_tipo": 7,
                "orden_item": orden_seq,
                "producto": nombre_fila,
                "precio_actual": it["precio_actual"],
                "precio_unitario": it["precio_unitario"],
                "disponible": it["disponible"],
            })
            orden_seq += 1

    return final_items


def extraer_objetos_json_por_sku(html, sku):
    decoder = json.JSONDecoder()
    objetos = []
    token = f'"{sku}"'
    pos = 0

    while True:
        idx = html.find(token, pos)
        if idx == -1:
            break
        pos = idx + len(token)

        inicio = idx
        while inicio > 0:
            inicio = html.rfind("{", 0, inicio)
            if inicio == -1:
                break
            try:
                obj, _ = decoder.raw_decode(html[inicio:])
                if isinstance(obj, dict) and str(obj.get("sku", "")).strip() == sku:
                    objetos.append(obj)
                    break
            except Exception:
                continue
    return objetos


def extraer_precio_de_obj_syf(obj):
    p_fmt = obj.get("price_formatted") or obj.get("formatted_price") or obj.get("price_with_tax")
    if p_fmt:
        return limpiar_clp(p_fmt)
    if obj.get("price") is not None:
        raw = float(obj["price"])
        return int(round(raw * 1.19)) if "." in str(obj["price"]) else int(round(raw))
    return 0


def obtener_syf_variantes(session):
    r = session.get(URL_SYF_BASE, headers=HEADERS, timeout=20)
    r.raise_for_status()
    html = r.text

    resultados = []
    for idx, v in enumerate(VARIANTES_SYF, start=1):
        sku = v["sku"]
        objetos = extraer_objetos_json_por_sku(html, sku)
        precio = 0
        disp = "No encontrado"

        for obj in objetos:
            precio = extraer_precio_de_obj_syf(obj)
            if precio > 0:
                disp = parsear_stock_syf(obj)
                break

        resultados.append({
            "tienda": "The SyF Store",
            "tipo": v["tipo"],
            "capacidad": v["capacidad"],
            "orden_tipo": v["orden_tipo"],
            "orden_item": idx,
            "producto": v["nombre"],
            "precio_actual": precio,
            "precio_unitario": calcular_precio_gramo(precio, v["gramos"]),
            "disponible": disp,
        })
    return resultados


def extraer_variantes_aroma_syf(html):
    decoder = json.JSONDecoder()
    variantes_por_sku = {}
    pos = 0

    while True:
        idx = html.find('"sku"', pos)
        if idx == -1:
            break
        pos = idx + 5

        inicio = idx
        while inicio > 0:
            inicio = html.rfind("{", 0, inicio)
            if inicio == -1:
                break
            try:
                obj, _ = decoder.raw_decode(html[inicio:])
                if isinstance(obj, dict) and "sku" in obj:
                    sku = str(obj.get("sku") or "").strip()
                    precio = extraer_precio_de_obj_syf(obj)
                    if sku and precio > 0 and sku not in variantes_por_sku:
                        variantes_por_sku[sku] = obj
                    break
            except Exception:
                continue

    var_base = None
    var_5kg = None

    for sku, obj in variantes_por_sku.items():
        partes = [sku, str(obj.get("name") or ""), str(obj.get("title") or "")]
        for clave in ("options", "values", "option_values"):
            val = obj.get(clave)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        partes.append(str(item.get("name") or item.get("value") or ""))
                    else:
                        partes.append(str(item))
            elif isinstance(val, dict):
                partes.extend(str(v) for v in val.values())

        texto_var = " ".join(partes)
        es_5kg = bool(
            re.search(r"(?:^|[^0-9])5\s*(?:kg|kilos?)\b", texto_var, re.IGNORECASE)
            or re.search(r"(?:^|[^0-9])5000\s*g\b", texto_var, re.IGNORECASE)
            or sku.upper().endswith("-5")
            or sku.upper().endswith("5KG")
        )

        if es_5kg:
            if var_5kg is None:
                var_5kg = (sku, obj, texto_var)
        else:
            if var_base is None:
                var_base = (sku, obj, texto_var)

    return var_base, var_5kg


def scrape_un_aroma(url_prod):
    for intento in range(3):
        try:
            r = requests.get(url_prod, headers=HEADERS, timeout=20)
            if r.status_code == 429:
                time.sleep(3 + intento * 3)
                continue
            r.raise_for_status()
            html = r.text

            m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
            if m_h1:
                titulo = html_lib.unescape(re.sub(r"<[^>]+>", " ", m_h1.group(1)))
            else:
                m_og = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']', html, re.IGNORECASE)
                titulo = html_lib.unescape(m_og.group(1)) if m_og else url_prod.split("/product/")[-1]

            titulo = re.sub(r"\s*[-|]\s*The SyF Store.*$", "", titulo, flags=re.IGNORECASE).strip()
            titulo = re.sub(r"\s+", " ", titulo)

            var_base, var_5kg = extraer_variantes_aroma_syf(html)
            items = []

            if var_base:
                _, obj_b, txt_b = var_base
                p_b = extraer_precio_de_obj_syf(obj_b)
                disp_b = parsear_stock_syf(obj_b)
                gramos_b = detectar_gramos_aroma(f"{titulo} {txt_b}")
                cap_b = f"{gramos_b} g" if gramos_b else "Estándar"
                items.append({
                    "tienda": "The SyF Store",
                    "tipo": "Aromas",
                    "capacidad": cap_b,
                    "orden_tipo": 6,
                    "producto": titulo,
                    "precio_actual": p_b,
                    "precio_unitario": calcular_precio_gramo(p_b, gramos_b),
                    "disponible": disp_b,
                })
            else:
                m_price = re.search(r'property=["\']product:price:amount["\'][^>]+content=["\']([\d.,]+)["\']', html, re.IGNORECASE)
                p_b = limpiar_clp(m_price.group(1)) if m_price else 0
                if p_b > 0:
                    gramos_b = detectar_gramos_aroma(titulo)
                    items.append({
                        "tienda": "The SyF Store",
                        "tipo": "Aromas",
                        "capacidad": f"{gramos_b} g" if gramos_b else "Estándar",
                        "orden_tipo": 6,
                        "producto": titulo,
                        "precio_actual": p_b,
                        "precio_unitario": calcular_precio_gramo(p_b, gramos_b),
                        "disponible": "Sí",
                    })

            if var_5kg:
                _, obj_5, _ = var_5kg
                p_5 = extraer_precio_de_obj_syf(obj_5)
                disp_5 = parsear_stock_syf(obj_5)
                if p_5 > 0:
                    items.append({
                        "tienda": "The SyF Store",
                        "tipo": "Aromas",
                        "capacidad": "5 kg",
                        "orden_tipo": 6,
                        "producto": f"↳ {titulo} (5 kg)",
                        "precio_actual": p_5,
                        "precio_unitario": calcular_precio_gramo(p_5, 5000),
                        "disponible": disp_5,
                    })

            return items
        except Exception:
            time.sleep(1.5)
    return []


def obtener_syf_aromas(session):
    slugs_vistos = set()
    urls_aromas = []

    for page in AROMAS_PAGINAS:
        url_pag = f"{AROMAS_COLLECTION_URL}?order=name&way=ASC&limit=24&page={page}"
        try:
            r = session.get(url_pag, headers=HEADERS, timeout=20)
            if r.status_code == 429:
                time.sleep(5)
                r = session.get(url_pag, headers=HEADERS, timeout=20)
            r.raise_for_status()
            body = r.text

            m_main = re.search(r"<main\b[^>]*>", body, re.IGNORECASE)
            if m_main:
                body = body[m_main.start():]
            m_foot = re.search(r"<footer\b[^>]*>", body, re.IGNORECASE)
            if m_foot:
                body = body[:m_foot.start()]

            encontrados_pag = re.findall(r'href=["\'](?:https?://www\.thesyfstore\.cl)?(/product/[a-zA-Z0-9_-]+)["\']', body)
            nuevos_en_pag = 0
            for path in encontrados_pag:
                slug = path.split("/product/")[-1]
                if "ac635818-base-royalblend-deluxe" in slug:
                    continue
                if slug not in slugs_vistos:
                    slugs_vistos.add(slug)
                    urls_aromas.append(f"{SYF_BASE_DOMAIN}{path}")
                    nuevos_en_pag += 1

            if nuevos_en_pag == 0:
                break
            time.sleep(0.4)
        except Exception as e:
            print(f"[AVISO] Error leyendo página {page} de aromas: {e}")

    resultados_por_idx = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        futuros = {executor.submit(scrape_un_aroma, u): i for i, u in enumerate(urls_aromas)}
        for fut in as_completed(futuros):
            idx = futuros[fut]
            resultados_por_idx[idx] = fut.result()

    final_aromas = []
    orden_seq = 1
    for i in range(len(urls_aromas)):
        for item in resultados_por_idx.get(i, []):
            item["orden_item"] = orden_seq
            orden_seq += 1
            final_aromas.append(item)

    return final_aromas


def cargar_historial():
    if WEBHOOK_SHEETS.startswith("http"):
        try:
            r = requests.get(WEBHOOK_SHEETS, timeout=25)
            if r.ok:
                data = r.json()
                if "ultimos" in data:
                    return (
                        data["ultimos"],
                        data.get("anteriores_distintos", {}),
                        data.get("minimos", {}),
                        data.get("maximos", {}),
                    )
        except Exception:
            pass

    ultimos, anteriores_distintos, minimos, maximos = {}, {}, {}, {}
    if not os.path.exists(ARCHIVO_CSV):
        return ultimos, anteriores_distintos, minimos, maximos

    with open(ARCHIVO_CSV, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            prod = row["producto"]
            p = int(row["precio_actual"])
            if p > 0:
                if prod in ultimos and ultimos[prod] != p:
                    anteriores_distintos[prod] = ultimos[prod]
                ultimos[prod] = p
                if prod not in minimos or p < minimos[prod]:
                    minimos[prod] = p
                if prod not in maximos or p > maximos[prod]:
                    maximos[prod] = p
    return ultimos, anteriores_distintos, minimos, maximos


def calcular_variacion_persistente(actual, previo, anterior_distinto):
    if previo is None:
        return "Nuevo registro"
    if actual != previo:
        diff = actual - previo
        return f"{diff:+d} CLP (antes ${previo:,})"
    if anterior_distinto is not None and anterior_distinto != actual:
        diff = actual - anterior_distinto
        return f"{diff:+d} CLP (antes ${anterior_distinto:,})"
    return "Sin cambios"


def main():
    ahora_dt = datetime.now(TZ_CHILE)
    fecha_str = ahora_dt.strftime("%Y-%m-%d")
    hora_str = ahora_dt.strftime("%H:%M:%S")

    ultimos, anteriores_distintos, minimos, maximos = cargar_historial()
    resultados = []

    with requests.Session() as session:
        try:
            resultados.extend(obtener_shopify_catalogo(session))
        except Exception as e:
            print(f"[ERROR] 1001 Envases: {e}")

        try:
            resultados.extend(obtener_syf_variantes(session))
        except Exception as e:
            print(f"[ERROR] The SyF Store Bases: {e}")

        try:
            resultados.extend(obtener_syf_aromas(session))
        except Exception as e:
            print(f"[ERROR] The SyF Store Aromas: {e}")

        try:
            resultados.extend(obtener_shopify_aromas(session))
        except Exception as e:
            print(f"[ERROR] 1001 Envases Aromas: {e}")

    filas = []
    for res in resultados:
        prod = res["producto"]
        actual = res["precio_actual"]
        previo = ultimos.get(prod)
        ant_dist = anteriores_distintos.get(prod)

        estado_cambio = calcular_variacion_persistente(actual, previo, ant_dist)

        min_h = min(minimos.get(prod, actual), actual) if actual > 0 else minimos.get(prod, 0)
        max_h = max(maximos.get(prod, actual), actual) if actual > 0 else maximos.get(prod, 0)

        fila = {
            "fecha": fecha_str,
            "hora": hora_str,
            "tienda": res["tienda"],
            "tipo": res["tipo"],
            "capacidad": res["capacidad"],
            "orden_tipo": res["orden_tipo"],
            "orden_item": res["orden_item"],
            "producto": prod,
            "precio_actual": actual,
            "precio_unitario": res["precio_unitario"],
            "variacion": estado_cambio,
            "minimo_historico": min_h,
            "maximo_historico": max_h,
            "disponible": res["disponible"],
        }
        filas.append(fila)

        unit_txt = f" | Unit/g: {res['precio_unitario']}" if res["precio_unitario"] != "-" else ""
        print(f"[{hora_str}] [{res['tipo']} - {res['capacidad']}] {prod}: ${actual:,} CLP{unit_txt} ({estado_cambio})")

    if WEBHOOK_SHEETS.startswith("http") and filas:
        try:
            resp = requests.post(
                WEBHOOK_SHEETS,
                json={"accion": "batch", "token": SHEET_TOKEN, "filas": filas},
                timeout=120,
            )
            print(f"[SHEET BATCH] {len(filas)} filas enviadas -> {resp.status_code}: {resp.text.strip()}")
        except requests.exceptions.ReadTimeout:
            print(f"[SHEET BATCH] {len(filas)} filas enviadas (Google sigue ordenando en segundo plano)")
        except Exception as e:
            print(f"[ERROR SHEET BATCH] {e}")

    try:
        archivo_nuevo = not os.path.exists(ARCHIVO_CSV)
        with open(ARCHIVO_CSV, mode="a", newline="", encoding="utf-8-sig") as f:
            campos = [
                "fecha", "hora", "tienda", "tipo", "capacidad", "producto",
                "precio_actual", "precio_unitario", "variacion",
                "minimo_historico", "maximo_historico", "disponible"
            ]
            writer = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
            if archivo_nuevo:
                writer.writeheader()
            writer.writerows(filas)
    except PermissionError:
        print("[AVISO] Cierra el CSV en Excel si quieres guardar también en local.")


if __name__ == "__main__":
    main()
