import csv
import json
import os
import re
import time
from datetime import datetime, timezone, timedelta
import requests

try:
    from zoneinfo import ZoneInfo
    TZ_CHILE = ZoneInfo("America/Santiago")
except Exception:
    TZ_CHILE = timezone(timedelta(hours=-3))

ARCHIVO_CSV = "historial_precios.csv"
WEBHOOK_SHEETS = "https://script.google.com/macros/s/AKfycbzeuZwg8A2CJXRHCG1nwQ73vaEu7Az2WT7lqKVr0aZ-pL0zkcnApc1pHJxZIVC90x_h/exec"

SHOPIFY_BASE = "https://importadora1001envases.cl"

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

    # --- 2. DIFUSORES MIKADO (150 ml -> 100 ml -> 90 ml -> 50 ml) ---
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "150 ml",
        "orden_tipo": 2,
        "medida": 150,
        "nombre": "Mikado 150ml Vidrio Ámbar",
        "handle": "mikado-150-ml-difusor-vidrio-ambar-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "150 ml",
        "orden_tipo": 2,
        "medida": 150,
        "nombre": "Mikado 150ml Vidrio Ámbar Recto",
        "handle": "copia-mikado-150-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "100 ml",
        "orden_tipo": 2,
        "medida": 100,
        "nombre": "Mikado 100ml Vidrio Ámbar Recto",
        "handle": "mikado-100-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "100 ml",
        "orden_tipo": 2,
        "medida": 100,
        "nombre": "Mikado 100ml Vidrio Transparente Recto",
        "handle": "mikado-100-ml-difusor-vidrio-transparente-recto-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "90 ml",
        "orden_tipo": 2,
        "medida": 90,
        "nombre": "Mikado 90ml Vidrio Ámbar",
        "handle": "mikado-90-ml-difusor-vidrio-ambar-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
        "nombre": "Mikado 50ml Vidrio Ámbar",
        "handle": "mikado-50-ml-difusor-vidrio-ambar-50-ml-con-tap-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
        "nombre": "Mikado 50ml Vidrio Ámbar Recto",
        "handle": "mikado-50-ml-difusor-vidrio-ambar-recto-con-tap-tapa-n-varillas-n",
    },
    {
        "tienda": "1001 Envases",
        "tipo": "Mikado",
        "capacidad": "50 ml",
        "orden_tipo": 2,
        "medida": 50,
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

URL_SYF_BASE = "https://www.thesyfstore.cl/product/ac635818-base-royalblend-deluxe"
VARIANTES_SYF = [
    {
        "sku": "AC635818-5",
        "tipo": "Base",
        "capacidad": "5 kg",
        "orden_tipo": 5,
        "medida": 5000,
        "nombre": "Base RoyalBlend Deluxe 5kg",
    },
    {
        "sku": "AC635818",
        "tipo": "Base",
        "capacidad": "850 g",
        "orden_tipo": 5,
        "medida": 850,
        "nombre": "Base RoyalBlend Deluxe 850g",
    },
]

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
    desc_limpia = re.sub(r"<[^>]+>", " ", prod.get("body_html") or "")

    patrones = [
        r"\b(?:pack|caja|bolsa|set)\s*(?:de\s*)?(\d+)\b",
        r"\b(\d+)\s*(?:unidades|unid\.?|un\.?|piezas|pcs)\b",
        r"\bx\s*(\d+)\s*(?:un|u\b)",
    ]
    for texto in (titulo, desc_limpia):
        for pat in patrones:
            m = re.search(pat, texto, re.IGNORECASE)
            if m and int(m.group(1)) > 0:
                return int(round(precio_actual / int(m.group(1))))

    # Si es venta unitaria (1 unidad), su precio unitario es el mismo precio
    return precio_actual


def parsear_item_shopify(prod, cfg):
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
        "medida": cfg["medida"],
        "producto": cfg["nombre"],
        "precio_actual": p_actual,
        "precio_unitario": p_unit,
        "disponible": disp,
    }


def obtener_shopify_catalogo(session):
    objetivos = {p["handle"]: p for p in PRODUCTOS_SHOPIFY}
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
                item = parsear_item_shopify(prod, objetivos[handle])
                if item:
                    encontrados[handle] = item
        time.sleep(0.8)

    # Respaldo individual por si algún handle no vino en products.json
    for cfg in PRODUCTOS_SHOPIFY:
        h = cfg["handle"]
        if h not in encontrados:
            try:
                r = session.get(f"{SHOPIFY_BASE}/products/{h}.json", headers=HEADERS, timeout=15)
                if r.ok and r.json().get("product"):
                    item = parsear_item_shopify(r.json()["product"], cfg)
                    if item:
                        encontrados[h] = item
            except Exception:
                pass

    ordenados = sorted(
        encontrados.values(),
        key=lambda x: (x["orden_tipo"], -x["medida"], x["producto"]),
    )
    return ordenados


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


def obtener_syf_variantes(session):
    r = session.get(URL_SYF_BASE, headers=HEADERS, timeout=20)
    r.raise_for_status()
    html = r.text

    resultados = []
    for v in VARIANTES_SYF:
        sku = v["sku"]
        objetos = extraer_objetos_json_por_sku(html, sku)
        precio = 0
        disp = "No encontrado"

        for obj in objetos:
            p_fmt = obj.get("price_formatted") or obj.get("formatted_price") or obj.get("price_with_tax")
            if p_fmt:
                precio = limpiar_clp(p_fmt)
            elif obj.get("price") is not None:
                raw = float(obj["price"])
                precio = int(round(raw * 1.19)) if "." in str(obj["price"]) else int(round(raw))

            if precio > 0:
                disp = parsear_stock_syf(obj)
                break

        resultados.append({
            "tienda": "The SyF Store",
            "tipo": v["tipo"],
            "capacidad": v["capacidad"],
            "orden_tipo": v["orden_tipo"],
            "medida": v["medida"],
            "producto": v["nombre"],
            "precio_actual": precio,
            "precio_unitario": "-",
            "disponible": disp,
        })
    return resultados


def cargar_historial():
    if WEBHOOK_SHEETS.startswith("http"):
        try:
            r = requests.get(WEBHOOK_SHEETS, timeout=15)
            if r.ok:
                data = r.json()
                if "ultimos" in data:
                    return data["ultimos"], data.get("minimos", {}), data.get("maximos", {})
        except Exception:
            pass

    ultimos, minimos, maximos = {}, {}, {}
    if not os.path.exists(ARCHIVO_CSV):
        return ultimos, minimos, maximos

    with open(ARCHIVO_CSV, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            prod = row["producto"]
            p = int(row["precio_actual"])
            if p > 0:
                ultimos[prod] = p
                if prod not in minimos or p < minimos[prod]:
                    minimos[prod] = p
                if prod not in maximos or p > maximos[prod]:
                    maximos[prod] = p
    return ultimos, minimos, maximos


def main():
    ahora_dt = datetime.now(TZ_CHILE)
    fecha_str = ahora_dt.strftime("%Y-%m-%d")
    hora_str = ahora_dt.strftime("%H:%M:%S")

    ultimos, minimos, maximos = cargar_historial()
    resultados = []

    with requests.Session() as session:
        try:
            resultados.extend(obtener_shopify_catalogo(session))
        except Exception as e:
            print(f"[ERROR] 1001 Envases: {e}")

        try:
            resultados.extend(obtener_syf_variantes(session))
        except Exception as e:
            print(f"[ERROR] The SyF Store: {e}")

    filas = []
    for res in resultados:
        prod = res["producto"]
        actual = res["precio_actual"]
        previo = ultimos.get(prod)

        diff = 0 if previo is None else actual - previo
        estado_cambio = (
            "Nuevo registro"
            if previo is None
            else ("Sin cambios" if diff == 0 else f"{diff:+d} CLP")
        )

        min_h = min(minimos.get(prod, actual), actual) if actual > 0 else minimos.get(prod, 0)
        max_h = max(maximos.get(prod, actual), actual) if actual > 0 else maximos.get(prod, 0)

        fila = {
            "fecha": fecha_str,
            "hora": hora_str,
            "tienda": res["tienda"],
            "tipo": res["tipo"],
            "capacidad": res["capacidad"],
            "orden_tipo": res["orden_tipo"],
            "medida": res["medida"],
            "producto": prod,
            "precio_actual": actual,
            "precio_unitario": res["precio_unitario"],
            "variacion": estado_cambio,
            "minimo_historico": min_h,
            "maximo_historico": max_h,
            "disponible": res["disponible"],
        }
        filas.append(fila)

        estado_sheet = ""
        if WEBHOOK_SHEETS.startswith("http"):
            try:
                resp = requests.post(WEBHOOK_SHEETS, json=fila, timeout=15)
                estado_sheet = " | Sheet: OK" if resp.text.strip() == "OK" else f" | Sheet AVISO: {resp.status_code}"
            except Exception as e:
                estado_sheet = f" | ERROR Sheet: {e}"

        unit_txt = f" | Unit: ${res['precio_unitario']} c/u" if res["precio_unitario"] != "-" else ""
        print(f"[{hora_str}] [{res['tipo']} - {res['capacidad']}] {prod}: ${actual:,} CLP{unit_txt} ({estado_cambio}){estado_sheet}")

    try:
        archivo_nuevo = not os.path.exists(ARCHIVO_CSV)
        with open(ARCHIVO_CSV, mode="a", newline="", encoding="utf-8-sig") as f:
            campos = [
                "fecha", "hora", "tienda", "tipo", "capacidad", "producto",
                "precio_actual", "precio_unitario", "variacion",
                "minimo_historico", "maximo_historico", "disponible"
            ]
            writer = csv.DictWriter(f, fieldnames=campos)
            if archivo_nuevo:
                writer.writeheader()
            writer.writerows(filas)
    except PermissionError:
        print("[AVISO] Cierra el CSV en Excel si quieres guardar también en local.")


if __name__ == "__main__":
    main()
