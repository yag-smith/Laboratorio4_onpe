# Consulta Electoral ONPE - Miembros de Mesa

Herramienta de automatizacion que consulta el portal de la ONPE (Oficina Nacional de Procesos Electorales) para verificar si una persona es miembro de mesa, obtener su cargo, ubicacion y local de votacion.

Portal consultado: https://consultaelectoral.onpe.gob.pe/inicio

## Que hace esta herramienta

- Consulta DNIs en el portal oficial de ONPE de forma automatizada
- Detecta si la persona es **Miembro de Mesa Titular** (Presidente, Secretario, Tercer Miembro) o **Suplente** (1 al 5)
- Extrae nombre completo, ubicacion (Region/Provincia/Distrito) y direccion del local de votacion
- Genera un archivo Excel con los resultados formateados y con colores
- Interfaz web para cargar DNIs y ver resultados en una tabla interactiva
- Los resultados se acumulan (no se pierden al hacer nuevas consultas)

## Tabla de resultados

| DNI | MIEMBRO DE MESA | NOMBRE | UBICACION | DIRECCION |
|-----|----------------|--------|-----------|-----------|
| 74412813 | NO ES MIEMBRO | DAVID NOE CARHUAZ VICANA | JUNIN / JAUJA / SAN LORENZO | IE PNP CAP ALIPIO PONCE VASQUEZ... |

## Estructura del proyecto

```
PC1-NUBE/
├── app.py                    # Servidor web Flask (vista web)
├── consulta_onpe.py          # Script de scraping con Playwright
├── requirements.txt          # Dependencias Python
├── templates/
│   └── index.html            # Interfaz web
├── static/                   # Archivos estaticos
├── Dockerfile                # Docker basico
├── Dockerfile.optimizado     # Docker con usuario no-root y healthcheck
├── Dockerfile.multistage     # Docker multi-stage (mas liviano)
├── .dockerignore
├── .gitignore
└── README.md
```

## Requisitos previos

- **Python 3.10+** (recomendado 3.12)
- **Docker** (opcional, si prefieres usar contenedores)
- Conexion a internet (para consultar el portal ONPE)

---

## Instalacion local

### Windows (PowerShell)

```powershell
# 1. Clonar el repositorio
git clone <URL_DEL_REPOSITORIO>
cd PC1-NUBE

# 2. Crear entorno virtual (opcional pero recomendado)
python -m venv venv
.\venv\Scripts\Activate

# 3. Instalar dependencias de Python
pip install -r requirements.txt

# 4. Instalar el navegador Chromium de Playwright
playwright install chromium

# 5. Ejecutar la aplicacion
python app.py
```

### Windows (CMD)

```cmd
:: 1. Clonar el repositorio
git clone <URL_DEL_REPOSITORIO>
cd PC1-NUBE

:: 2. Crear entorno virtual (opcional pero recomendado)
python -m venv venv
venv\Scripts\activate

:: 3. Instalar dependencias de Python
pip install -r requirements.txt

:: 4. Instalar el navegador Chromium de Playwright
playwright install chromium

:: 5. Ejecutar la aplicacion
python app.py
```

### Windows (Git Bash / MSYS2)

```bash
# 1. Clonar el repositorio
git clone <URL_DEL_REPOSITORIO>
cd PC1-NUBE

# 2. Crear entorno virtual (opcional pero recomendado)
python -m venv venv
source venv/Scripts/activate

# 3. Instalar dependencias de Python
pip install -r requirements.txt

# 4. Instalar el navegador Chromium de Playwright
playwright install chromium

# 5. Ejecutar la aplicacion
python app.py
```

### Linux (Ubuntu/Debian)

```bash
# 1. Instalar Python si no lo tienes
sudo apt update
sudo apt install python3 python3-pip python3-venv git -y

# 2. Clonar el repositorio
git clone <URL_DEL_REPOSITORIO>
cd PC1-NUBE

# 3. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# 4. Instalar dependencias de Python
pip install -r requirements.txt

# 5. Instalar Chromium y sus dependencias del sistema
playwright install chromium
playwright install-deps chromium

# 6. Ejecutar la aplicacion
python app.py
```

### macOS

```bash
# 1. Instalar Python si no lo tienes (con Homebrew)
brew install python3 git

# 2. Clonar el repositorio
git clone <URL_DEL_REPOSITORIO>
cd PC1-NUBE

# 3. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# 4. Instalar dependencias de Python
pip install -r requirements.txt

# 5. Instalar Chromium de Playwright
playwright install chromium

# 6. Ejecutar la aplicacion
python app.py
```

Una vez ejecutado, abrir en el navegador: **http://localhost:5000**

---

## Instalacion con Docker

No necesitas instalar Python ni Playwright. Solo necesitas Docker.

### Construir las imagenes

```bash
# Basico (1.84 GB)
docker build -t consulta-onpe:basico .

# Optimizado (861 MB) - usuario no-root, healthcheck
docker build -f Dockerfile.optimizado -t consulta-onpe:optimizado .

# Multi-stage (879 MB) - 2 etapas de construccion
docker build -f Dockerfile.multistage -t consulta-onpe:multistage .
```

### Ejecutar

```bash
# Usar cualquiera de las 3 imagenes:
docker run -p 5000:5000 consulta-onpe:basico
docker run -p 5000:5000 consulta-onpe:optimizado
docker run -p 5000:5000 consulta-onpe:multistage
```

Abrir en el navegador: **http://localhost:5000**

### Ver el peso de las imagenes

```bash
docker images consulta-onpe
```

### Detener el contenedor

```bash
# Ver contenedores activos
docker ps

# Detener por ID o nombre
docker stop <CONTAINER_ID>
```

---

## Diferencias entre los Dockerfiles

| Caracteristica | Basico | Optimizado | Multi-stage |
|---|---|---|---|
| Tamano | 1.84 GB | 861 MB | 879 MB |
| Usuario no-root | No | Si | Si |
| Healthcheck | No | Si | Si |
| Limpieza de cache | No | Si | Si |
| Etapas de build | 1 | 1 | 2 (builder + runtime) |
| Variables ENV optimizadas | No | Si | Si |

---

## Como usar la aplicacion

### Paso 1: Ingresar DNIs

En la interfaz web, escribe los DNIs en el campo de texto (uno por linea):

```
74412813
12345678
87654321
```

### Paso 2: Cargar DNIs

Haz clic en el boton **"Cargar DNIs"**. El sistema validara que cada DNI tenga 8 digitos.

### Paso 3: Iniciar consulta

Haz clic en **"Iniciar Consulta"**. El sistema abrira un navegador automatizado que consultara cada DNI en el portal de ONPE.

> **Nota:** Se abrira brevemente una ventana de Chromium durante la consulta. No la cierres manualmente, se cierra sola.

### Paso 4: Ver resultados

Los resultados aparecen en la tabla con:
- **DNI**: Numero de documento
- **Miembro de Mesa**: Cargo (Titular - Presidente/Secretario/Tercer Miembro, Suplente 1-5, o No es Miembro)
- **Nombre**: Nombre completo
- **Ubicacion**: Region / Provincia / Distrito
- **Direccion**: Local de votacion con direccion y referencia

### Paso 5: Filtrar y descargar

- Usa los filtros: **Todos**, **Titulares**, **Suplentes**, **No Miembros**
- Descarga los resultados en Excel con el boton **"Descargar Excel"**
- El Excel tiene colores: verde (titulares), amarillo (suplentes)

### Acumulacion de resultados

- Cada nueva consulta **agrega** resultados a los existentes
- Los DNIs ya consultados se saltan automaticamente
- Para empezar de cero, usa el boton rojo **"Borrar Todo"**

---

## Ejecucion directa por consola (sin vista web)

Si prefieres ejecutar el script directamente sin la interfaz web:

```bash
# Crear un archivo dni_lista.xlsx con una columna "DNI" y los DNIs a consultar
# Luego ejecutar:
python consulta_onpe.py
```

Esto genera:
- `resultados_miembros_mesa.xlsx` - Excel con resultados
- `resultados.json` - JSON con resultados

---

## Tecnologias utilizadas

- **Python 3.12** - Lenguaje principal
- **Playwright** - Automatizacion del navegador (trae su propio Chromium, no requiere Chrome instalado)
- **Flask** - Servidor web para la interfaz
- **OpenPyXL** - Lectura/escritura de archivos Excel
- **Docker** - Contenedorizacion

---

## Notas importantes

- Playwright descarga su propio navegador Chromium. **No necesitas tener Chrome, Edge ni ningun navegador instalado**.
- El portal de ONPE no funciona en modo headless (invisible), por lo que durante la consulta se abre una ventana de Chromium brevemente.
- Respeta el uso del portal. No hagas consultas masivas para no sobrecargar el servidor de ONPE.
- Los datos consultados son de acceso publico en el portal de ONPE.
