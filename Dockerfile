# =============================================================
# Dockerfile - Consulta Electoral ONPE (Basico)
# Usa Playwright + Chromium para scraping del portal ONPE
# =============================================================
FROM python:3.12-slim

WORKDIR /app

# Instalar dependencias de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Instalar Chromium de Playwright y sus dependencias del sistema
RUN playwright install chromium && playwright install-deps chromium

# Copiar codigo fuente
COPY consulta_onpe.py .
COPY app.py .
COPY templates/ templates/
COPY static/ static/

EXPOSE 5000

CMD ["python", "app.py"]
