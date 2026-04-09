"""
Vista Web - Consulta Electoral ONPE
Interfaz para cargar DNIs, ejecutar consultas y ver resultados.
Ejecutar: python app.py
Abrir: http://localhost:5000
"""

import os
import json
import subprocess
import threading
from flask import Flask, render_template, request, jsonify, send_file
from openpyxl import load_workbook, Workbook

app = Flask(__name__, template_folder="templates", static_folder="static")

ARCHIVO_ENTRADA = "dni_lista.xlsx"
ARCHIVO_SALIDA = "resultados_miembros_mesa.xlsx"
ARCHIVO_JSON = "resultados.json"

# Estado global de la consulta
estado_consulta = {
    "en_proceso": False,
    "progreso": 0,
    "total": 0,
    "mensaje": "Listo",
}


@app.route("/")
def index():
    """Pagina principal."""
    resultados = []
    if os.path.exists(ARCHIVO_JSON):
        with open(ARCHIVO_JSON, "r", encoding="utf-8") as f:
            resultados = json.load(f)
    return render_template("index.html", resultados=resultados)


@app.route("/api/cargar-dnis", methods=["POST"])
def cargar_dnis():
    """Recibe una lista de DNIs y la guarda en el Excel de entrada."""
    data = request.get_json()
    dnis = data.get("dnis", [])

    if not dnis:
        return jsonify({"error": "No se proporcionaron DNIs"}), 400

    # Validar DNIs
    dnis_validos = []
    dnis_invalidos = []
    for dni in dnis:
        dni = str(dni).strip()
        if len(dni) == 8 and dni.isdigit():
            dnis_validos.append(dni)
        elif dni:
            dnis_invalidos.append(dni)

    # Leer DNIs ya consultados para no repetir
    dnis_ya_consultados = set()
    if os.path.exists(ARCHIVO_JSON):
        with open(ARCHIVO_JSON, "r", encoding="utf-8") as f:
            for r in json.load(f):
                dnis_ya_consultados.add(r["DNI"])

    # Filtrar los que ya fueron consultados
    dnis_nuevos = [d for d in dnis_validos if d not in dnis_ya_consultados]
    dnis_repetidos = [d for d in dnis_validos if d in dnis_ya_consultados]

    if not dnis_nuevos:
        return jsonify({
            "mensaje": "Todos los DNIs ya fueron consultados anteriormente",
            "validos": 0,
            "invalidos": dnis_invalidos,
            "repetidos": dnis_repetidos,
        })

    # Crear Excel de entrada solo con los nuevos
    wb = Workbook()
    ws = wb.active
    ws.title = "DNIs"
    ws.append(["DNI"])
    for dni in dnis_nuevos:
        ws.append([dni])
    wb.save(ARCHIVO_ENTRADA)

    msg = f"{len(dnis_nuevos)} DNIs nuevos cargados"
    if dnis_repetidos:
        msg += f" | {len(dnis_repetidos)} ya consultados (se mantienen)"

    return jsonify({
        "mensaje": msg,
        "validos": len(dnis_nuevos),
        "invalidos": dnis_invalidos,
        "repetidos": dnis_repetidos,
    })


@app.route("/api/consultar", methods=["POST"])
def ejecutar_consulta():
    """Ejecuta el script de consulta en un hilo separado."""
    global estado_consulta

    if estado_consulta["en_proceso"]:
        return jsonify({"error": "Ya hay una consulta en proceso"}), 409

    if not os.path.exists(ARCHIVO_ENTRADA):
        return jsonify({"error": "Primero carga los DNIs"}), 400

    def run_consulta():
        global estado_consulta
        estado_consulta["en_proceso"] = True
        estado_consulta["mensaje"] = "Ejecutando consulta..."
        try:
            subprocess.run(
                ["python", "consulta_onpe.py"],
                capture_output=True,
                text=True,
                timeout=600,
            )
            estado_consulta["mensaje"] = "Consulta completada"
        except subprocess.TimeoutExpired:
            estado_consulta["mensaje"] = "Timeout: la consulta tardo demasiado"
        except Exception as e:
            estado_consulta["mensaje"] = f"Error: {e}"
        finally:
            estado_consulta["en_proceso"] = False

    thread = threading.Thread(target=run_consulta, daemon=True)
    thread.start()

    return jsonify({"mensaje": "Consulta iniciada"})


@app.route("/api/estado")
def obtener_estado():
    """Retorna el estado actual de la consulta."""
    return jsonify(estado_consulta)


@app.route("/api/resultados")
def obtener_resultados():
    """Retorna los resultados en JSON."""
    if not os.path.exists(ARCHIVO_JSON):
        return jsonify([])
    with open(ARCHIVO_JSON, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/api/limpiar", methods=["POST"])
def limpiar_resultados():
    """Elimina todos los resultados acumulados."""
    for archivo in [ARCHIVO_JSON, ARCHIVO_SALIDA, ARCHIVO_ENTRADA]:
        if os.path.exists(archivo):
            os.remove(archivo)
    return jsonify({"mensaje": "Resultados eliminados. Puedes empezar de cero."})


@app.route("/api/descargar-excel")
def descargar_excel():
    """Descarga el archivo Excel de resultados."""
    if not os.path.exists(ARCHIVO_SALIDA):
        return jsonify({"error": "No hay resultados para descargar"}), 404
    return send_file(
        ARCHIVO_SALIDA,
        as_attachment=True,
        download_name="resultados_miembros_mesa.xlsx",
    )


if __name__ == "__main__":
    os.makedirs("templates", exist_ok=True)
    os.makedirs("static", exist_ok=True)
    print("=" * 50)
    print("  CONSULTA ONPE - Vista Web")
    print("  Abrir: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host="0.0.0.0", port=5000)
