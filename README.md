# Proyecto: CLI SQLite autogenerado (CSV por defecto, queries en JSON)

Este proyecto crea un **CLI en Python** que se **autoconfigura** a partir de:

* **Migraciones SQL** en `./sql` (cada archivo `.sql` crea/actualiza tablas).
* **Consultas declarativas** en **JSON** dentro de `./queries` (sin dependencias extra).

> Pensado para integrarse fácil con **Excel**: el comando `list` y las consultas imprimen **CSV en stdout**, que puedes redirigir a un archivo `.csv` y abrir en Excel.

---

## 🧰 Requisitos

* Python **3.9+**
* **Sin dependencias obligatorias**.
* Opcional (solo si usarás `--xlsx` o `load-csv`):

  ```bash
  pip install pandas openpyxl
  ```

---

## 📁 Estructura del proyecto

```
datos/                 # base de datos (app.db por defecto)
sql/                   # migraciones .sql (se aplican con 'migrate')
queries/               # consultas declarativas .json
app/
  ├─ config.py         # rutas y config
  ├─ db.py             # conexión + migraciones
  ├─ io.py             # CSV/XLSX (stdout/archivos)
  ├─ repo.py           # repositorio genérico CRUD
  ├─ autogen.py        # introspección del esquema y CLI dinámico (tablas)
  ├─ queries_loader.py # carga JSON y CLI dinámico (consultas)
  └─ cli.py            # punto de entrada ('python -m app.cli')
```

---

## 🚀 Primeros pasos

1. **Crear el proyecto (si usaste el script)**

```bash
# Ejemplo si generaste con bootstrap_proyecto_json.sh
cd MiProyectoAuto
```

2. **Aplicar migraciones** (crea las tablas definidas en `sql/*.sql`):

```bash
python -m app.cli migrate
# => OK
```

> **Tip:** Cambia la ruta de la DB con una variable de entorno:
>
> * Linux/macOS:
>
>   ```bash
>   APP_DB=/ruta/otra.db python -m app.cli migrate
>   ```
> * Windows (PowerShell):
>
>   ```powershell
>   $env:APP_DB="C:\ruta\otra.db"; python -m app.cli migrate
>   ```

---

## ✏️ CRUD autogenerado por tabla

Para **cada tabla** detectada (ej. `clientes`), el CLI expone:

* `insert` (INSERT)
* `update` (UPDATE)
* `delete` (DELETE)
* `list` (SELECT con filtro opcional)
* `load-csv` (carga masiva desde CSV; requiere `pandas`)

### Ejemplos con la tabla `clientes`

```bash
# Insertar
python -m app.cli clientes insert --nombre "Ana Gómez" --correo ana@correo.com --activo 1 --fecha_nac 1992-01-30

# Listar (CSV en stdout)
python -m app.cli clientes list

# Listar con filtro (aplica LIKE sobre todas las columnas de texto)
python -m app.cli clientes list --filter Ana

# Exportar al mismo tiempo
python -m app.cli clientes list --csv ./out/clientes.csv --xlsx ./out/clientes.xlsx

# Actualizar (por id)
python -m app.cli clientes update 1 --nombre "Ana G." --activo 1

# Eliminar (por id)
python -m app.cli clientes delete 1

# Carga masiva desde CSV (cabeceras deben coincidir con las columnas)
python -m app.cli clientes load-csv ./import/clientes.csv
```

> **Salida CSV por defecto:** `list` siempre imprime CSV a **stdout**.
> Para guardar a archivo: `python -m app.cli clientes list > clientes.csv`

---

## 🧩 Añadir una **nueva tabla** (sin tocar código)

1. Crea una migración, p. ej. `sql/002_init_productos.sql`:

```sql
CREATE TABLE IF NOT EXISTS productos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sku TEXT NOT NULL UNIQUE,
  nombre TEXT NOT NULL,
  precio REAL NOT NULL,
  activo INTEGER NOT NULL DEFAULT 1
);
```

2. Aplica migraciones:

```bash
python -m app.cli migrate
```

3. ¡Listo! Ya tienes comandos:

```bash
python -m app.cli productos insert --sku P-01 --nombre "Lapicero" --precio 1.2 --activo 1
python -m app.cli productos list --filter Lapi --csv ./out/prod.csv
python -m app.cli productos update 3 --precio 1.5
python -m app.cli productos delete 3
python -m app.cli productos load-csv ./import/prod.csv
```

---

## 🔎 Consultas declarativas en **JSON**

Coloca archivos `.json` en `queries/`. Cada archivo define un **grupo** (el nombre del archivo) con una **lista** de consultas.

### Esquema JSON

Cada consulta es un objeto:

* `name` (string): nombre del subcomando.
* `sql` (string): consulta SQL con `?` como placeholders.
* `params` (array, opcional): nombres de parámetros en el **mismo orden** que los `?`.

```json
[
  {
    "name": "activos",
    "sql": "SELECT id, nombre, correo FROM clientes WHERE activo = 1 ORDER BY id DESC"
  },
  {
    "name": "buscar_por_nombre",
    "params": ["q"],
    "sql": "SELECT id, nombre, correo, activo FROM clientes WHERE nombre LIKE '%' || ? || '%' ORDER BY id DESC"
  }
]
```

Guárdalo como `queries/clientes.json`.

### Ejecutar consultas

```bash
# Sin parámetros
python -m app.cli query clientes activos

# Con parámetros (orden de flags da igual; el binding respeta el orden de 'params')
python -m app.cli query clientes buscar_por_nombre --q Ana

# Exportar resultados
python -m app.cli query clientes activos --csv ./out/activos.csv --xlsx ./out/activos.xlsx
```

### Varios parámetros (ejemplos)

**Rango de precio (2 params):**

```json
[
  {
    "name": "por_precio",
    "params": ["min", "max"],
    "sql": "SELECT id, sku, nombre, precio FROM productos WHERE precio BETWEEN ? AND ? ORDER BY precio ASC"
  }
]
```

Uso:

```bash
python -m app.cli query productos por_precio --min 1000 --max 5000
```

**Buscar en varias columnas (repite el nombre en `params`):**

```json
[
  {
    "name": "buscar",
    "params": ["q", "q"],
    "sql": "SELECT id, sku, nombre FROM productos WHERE nombre LIKE '%'||?||'%' OR sku LIKE '%'||?||'%' ORDER BY id DESC"
  }
]
```

Uso:

```bash
python -m app.cli query productos buscar --q lapiz
```

**Fechas (2 params):**

```json
[
  {
    "name": "nacidos_entre",
    "params": ["desde", "hasta"],
    "sql": "SELECT id, nombre, fecha_nac FROM clientes WHERE date(fecha_nac) BETWEEN date(?) AND date(?) ORDER BY fecha_nac"
  }
]
```

Uso:

```bash
python -m app.cli query clientes nacidos_entre --desde 1990-01-01 --hasta 1995-12-31
```

**IN con lista variable (1 param CSV):**

```json
[
  {
    "name": "por_ids",
    "params": ["ids_csv"],
    "sql": "SELECT id, nombre FROM clientes WHERE instr(','||?||',', ','||CAST(id AS TEXT)||',') > 0 ORDER BY id"
  }
]
```

Uso:

```bash
python -m app.cli query clientes por_ids --ids_csv "1,3,8"
```

> ⚠️ **Importante**: No se pueden parametrizar nombres de columnas ni el `ORDER BY` con `?`. Si necesitas variantes, crea consultas separadas.

---

## 📤 Integración rápida con Excel (opcional)

* **Abrir CSV**: redirige la salida a un `.csv` y ábrelo en Excel.

  ```bash
  python -m app.cli clientes list > clientes.csv
  ```
* **Desde VBA** (llamando al CLI): usa `Shell` para ejecutar el comando y luego abre el CSV resultante. (Detallado a pedido).

---

## 🪛 Solución de problemas

* `python: command not found` → Instala Python 3 y agrega a PATH.
* `ModuleNotFoundError: No module named 'pandas'` → Instala `pandas` si usarás `--xlsx` o `load-csv`.
* `no such table: ...` → Asegúrate de correr `python -m app.cli migrate`.
* `UNIQUE constraint failed: ...` → Estás insertando un duplicado en una columna `UNIQUE`.
* CSV vacío → No hay filas que cumplan la condición; revisa filtros/params.

---

## 🧪 Buenas prácticas

* Usa formato de fecha `YYYY-MM-DD`.
* Para decimales, usa `.` (punto).
* Evita separadores de miles en números.
* Mantén **un archivo `.sql` por cambio de esquema** (001, 002, 003…).
* En `queries/*.json`, **respeta el orden** de `params` respecto a los `?`.

---

## ✅ Resumen

* **Tablas nuevas** → agrega `.sql` en `sql/` → `migrate`.
* **Consultas nuevas** → agrega `.json` en `queries/` → ejecutar `app query`.
* **CSV por defecto** en stdout; `--csv/--xlsx` para exportar.
* **Sin dependencias** si usas solo JSON y CSV.
