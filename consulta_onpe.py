"""
Consulta Electoral ONPE - Verificacion de Miembros de Mesa
Lee DNIs desde un archivo Excel, consulta el portal de ONPE
y genera un reporte con los resultados.
Portal: https://consultaelectoral.onpe.gob.pe/inicio
Usa Playwright (Chromium) para la automatizacion.
"""

import sys
import os
import json
import re
from openpyxl import load_workbook, Workbook
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

URL_ONPE = "https://consultaelectoral.onpe.gob.pe/inicio"
ARCHIVO_ENTRADA = "dni_lista.xlsx"
ARCHIVO_SALIDA = "resultados_miembros_mesa.xlsx"
ARCHIVO_JSON = "resultados.json"


def leer_dnis(archivo):
    """Lee la lista de DNIs desde el archivo Excel."""
    if not os.path.exists(archivo):
        print(f"[ERROR] No se encontro el archivo: {archivo}")
        print("Crea un archivo Excel con una columna 'DNI' en la primera hoja.")
        sys.exit(1)

    wb = load_workbook(archivo)
    ws = wb.active
    dnis = []

    for row in ws.iter_rows(min_row=2, max_col=1, values_only=True):
        if row[0] is not None:
            dni = str(row[0]).strip()
            if len(dni) == 8 and dni.isdigit():
                dnis.append(dni)
            else:
                print(f"[AVISO] DNI invalido ignorado: {row[0]}")

    wb.close()
    print(f"[INFO] Se encontraron {len(dnis)} DNIs validos.")
    return dnis


def detectar_cargo(texto):
    """
    Detecta el cargo del miembro de mesa desde el texto visible de la pagina.
    Cargos: Presidente, Secretario, Tercer Miembro (titulares)
            Suplente 1 al 5
    """
    texto = texto.lower()

    # No es miembro
    if "no eres miembro de mesa" in texto:
        return "NO ES MIEMBRO"

    # Titulares
    if "presidente" in texto:
        return "TITULAR - PRESIDENTE"
    if "secretario" in texto:
        return "TITULAR - SECRETARIO"
    if "tercer miembro" in texto:
        return "TITULAR - TERCER MIEMBRO"

    # Suplentes con numero
    suplente_match = re.search(r'suplente\s*[:\-]?\s*(\d)', texto)
    if suplente_match:
        return f"SUPLENTE {suplente_match.group(1)}"

    # Suplentes por ordinal
    ordinales = {
        "primer suplente": "SUPLENTE 1",
        "segundo suplente": "SUPLENTE 2",
        "tercer suplente": "SUPLENTE 3",
        "cuarto suplente": "SUPLENTE 4",
        "quinto suplente": "SUPLENTE 5",
    }
    for patron, cargo in ordinales.items():
        if patron in texto:
            return cargo

    # Titulares con numero
    titular_match = re.search(r'titular\s*[:\-]?\s*(\d)', texto)
    if titular_match:
        return f"TITULAR {titular_match.group(1)}"

    # Si menciona "eres miembro de mesa" sin cargo especifico
    if "eres miembro de mesa" in texto or "miembro de mesa" in texto:
        return "MIEMBRO DE MESA (cargo no especificado)"

    return "NO ES MIEMBRO"


def consultar_dni(page, dni):
    """Consulta un DNI en el portal de ONPE usando Playwright."""
    resultado = {
        "DNI": dni,
        "MIEMBRO_DE_MESA": "NO ES MIEMBRO",
        "NOMBRE": "",
        "UBICACION": "",
        "DIRECCION": "",
    }

    try:
        page.goto(URL_ONPE, wait_until="networkidle", timeout=30000)

        # Esperar que Angular renderice el formulario
        page.wait_for_selector("#mat-input-0", timeout=15000)
        page.wait_for_timeout(2000)

        # Llenar campo DNI (Angular Material input)
        page.fill("#mat-input-0", dni)
        page.wait_for_timeout(500)

        # Click en CONSULTAR
        page.click(".button_consulta")

        # Esperar que cargue el resultado
        page.wait_for_timeout(5000)

        # Obtener texto visible de la pagina
        texto = page.inner_text("body")

        # Detectar cargo
        resultado["MIEMBRO_DE_MESA"] = detectar_cargo(texto)

        # Extraer nombre - buscar despues de "Nombres y Apellidos"
        nombre_match = re.search(
            r'Nombres y Apellidos\s*\n\s*(.+)',
            texto
        )
        if nombre_match:
            resultado["NOMBRE"] = nombre_match.group(1).strip()

        # Extraer ubicacion - buscar Region / Provincia / Distrito
        ubigeo_match = re.search(
            r'Regi[oó]n\s*/\s*Provincia\s*/\s*Distrito\s*\n\s*(.+)',
            texto
        )
        if ubigeo_match:
            resultado["UBICACION"] = ubigeo_match.group(1).strip()

        # Extraer direccion del local de votacion
        # Buscar el nombre del local y la direccion
        local_match = re.search(
            r'Tu local de votaci[oó]n\s*.*?\n\s*.*?\n\s*(.+?)(?:\n)',
            texto
        )
        # Buscar nombre del local (viene despues de "ver Mapa" o similar)
        lineas = texto.split('\n')
        local_nombre = ""
        local_dir = ""
        local_ref = ""
        mesa_num = ""

        for i, linea in enumerate(lineas):
            linea_limpia = linea.strip()
            # El nombre del local suele ser una linea con IE, COLEGIO, ESCUELA, etc.
            if re.match(r'^(IE |I\.E\.|COLEGIO|ESCUELA|UNIVERSIDAD|CENTRO|LOCAL|INST)', linea_limpia, re.IGNORECASE):
                local_nombre = linea_limpia
            # La direccion suele empezar con AV, JR, CALLE, PASAJE, etc.
            if re.match(r'^(AV |JR |CALLE|PASAJE|JIRON|CARRETERA|PROLONGACION)', linea_limpia, re.IGNORECASE):
                local_dir = linea_limpia
            # Referencia
            if linea_limpia.startswith("Referencia:"):
                local_ref = linea_limpia
            # Mesa
            if "de Mesa:" in linea and i + 1 < len(lineas):
                mesa_num = lineas[i].strip().split(":")[-1].strip()
                if not mesa_num and i + 1 < len(lineas):
                    mesa_num = lineas[i + 1].strip()

        # Construir direccion completa
        direccion_partes = []
        if local_nombre:
            direccion_partes.append(local_nombre)
        if local_dir:
            direccion_partes.append(local_dir)
        if local_ref:
            direccion_partes.append(local_ref)

        resultado["DIRECCION"] = " | ".join(direccion_partes)

    except PWTimeout:
        print(f"  [ERROR] Timeout consultando DNI {dni}")
    except Exception as e:
        print(f"  [ERROR] Error consultando DNI {dni}: {e}")

    return resultado


def guardar_resultados(resultados, archivo):
    """Guarda los resultados en un archivo Excel con formato."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Miembros de Mesa"

    from openpyxl.styles import Font, PatternFill, Alignment

    encabezados = ["DNI", "MIEMBRO DE MESA", "NOMBRE", "UBICACION", "DIRECCION"]
    ws.append(encabezados)

    for col_num, header in enumerate(encabezados, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = Font(bold=True, color="FFFFFF", size=11)
        cell.fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")

    for r in resultados:
        ws.append([
            r["DNI"],
            r["MIEMBRO_DE_MESA"],
            r["NOMBRE"],
            r["UBICACION"],
            r["DIRECCION"],
        ])

    anchos = [12, 30, 35, 35, 60]
    for i, ancho in enumerate(anchos, 1):
        ws.column_dimensions[chr(64 + i)].width = ancho

    verde = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    amarillo = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

    for row in ws.iter_rows(min_row=2, max_col=5):
        cargo = str(row[1].value or "")
        if "TITULAR" in cargo:
            for cell in row:
                cell.fill = verde
        elif "SUPLENTE" in cargo:
            for cell in row:
                cell.fill = amarillo

    wb.save(archivo)
    print(f"\n[OK] Resultados guardados en: {archivo}")


def cargar_resultados_previos(archivo):
    """Carga resultados previos del JSON si existe."""
    if os.path.exists(archivo):
        with open(archivo, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def guardar_json(resultados, archivo):
    """Guarda los resultados en JSON para la vista web."""
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print(f"[OK] JSON guardado en: {archivo}")


def main():
    print("=" * 60)
    print("  CONSULTA ELECTORAL ONPE - MIEMBROS DE MESA")
    print("=" * 60)
    print(f"  Portal: {URL_ONPE}")
    print(f"  Archivo de entrada: {ARCHIVO_ENTRADA}")
    print(f"  Archivo de salida:  {ARCHIVO_SALIDA}")
    print("=" * 60)

    dnis = leer_dnis(ARCHIVO_ENTRADA)
    if not dnis:
        print("[ERROR] No se encontraron DNIs validos.")
        sys.exit(1)

    # Cargar resultados previos para acumular
    resultados_previos = cargar_resultados_previos(ARCHIVO_JSON)
    dnis_ya_consultados = {r["DNI"] for r in resultados_previos}

    # Filtrar DNIs que ya fueron consultados
    dnis_nuevos = [d for d in dnis if d not in dnis_ya_consultados]
    if not dnis_nuevos:
        print("[INFO] Todos los DNIs ya fueron consultados. No hay nuevos.")
        print(f"[INFO] Resultados acumulados: {len(resultados_previos)}")
        return

    print(f"[INFO] {len(dnis_nuevos)} DNIs nuevos a consultar ({len(dnis_ya_consultados)} ya consultados)")
    print("\n[INFO] Iniciando navegador...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        resultados = list(resultados_previos)  # Empezar con los previos
        total = len(dnis_nuevos)

        for i, dni in enumerate(dnis_nuevos, 1):
            print(f"\n[{i}/{total}] Consultando DNI: {dni}...")
            resultado = consultar_dni(page, dni)

            cargo = resultado["MIEMBRO_DE_MESA"]
            print(f"  -> Cargo: {cargo}")
            if resultado["NOMBRE"]:
                print(f"  -> Nombre: {resultado['NOMBRE']}")
            if resultado["UBICACION"]:
                print(f"  -> Ubicacion: {resultado['UBICACION']}")
            if resultado["DIRECCION"]:
                print(f"  -> Direccion: {resultado['DIRECCION']}")

            resultados.append(resultado)

            if i < total:
                page.wait_for_timeout(2000)

        browser.close()
        print("\n[INFO] Navegador cerrado.")

    guardar_resultados(resultados, ARCHIVO_SALIDA)
    guardar_json(resultados, ARCHIVO_JSON)

    titulares = sum(1 for r in resultados if "TITULAR" in r["MIEMBRO_DE_MESA"])
    suplentes = sum(1 for r in resultados if "SUPLENTE" in r["MIEMBRO_DE_MESA"])
    no_miembros = sum(1 for r in resultados if r["MIEMBRO_DE_MESA"] == "NO ES MIEMBRO")

    print(f"\n{'=' * 60}")
    print(f"  RESUMEN")
    print(f"  Total consultados:  {total}")
    print(f"  Titulares:          {titulares}")
    print(f"  Suplentes:          {suplentes}")
    print(f"  No son miembros:    {no_miembros}")
    print(f"{'=' * 60}")
    print(f"\n  Abre http://localhost:5000 para ver los resultados.")


if __name__ == "__main__":
    main()
