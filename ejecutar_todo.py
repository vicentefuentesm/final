"""
Ejecuta el análisis completo del Hito 3 con un solo comando:

    python ejecutar_todo.py

Pasos:
  1. Notebook 01: diagnóstico de coyuntura y relaciones.
  2. Notebook 02: modelos, evaluación fuera de muestra y proyección
     (guarda la proyección como tabla en la base SQL).
  3. Dashboard en Python (dashboard/dashboard_imacec.png).
  4. Informe PDF y presentación PPTX (carpeta docs/).

Usa la base data/coyuntura.db que ya existe. Para volver a descargar los datos
desde la API del Banco Central (necesita el archivo .env con credenciales):

    python src/carga_db.py --hasta 2026-10-31
"""
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def correr(descripcion, comando):
    print(f"\n>>> {descripcion}")
    inicio = time.time()
    resultado = subprocess.run(comando, cwd=RAIZ)
    if resultado.returncode != 0:
        sys.exit(f"[ERROR] Falló: {descripcion}. Revisa el mensaje de arriba.")
    print(f"    [OK] en {time.time() - inicio:.0f} s")


if not (RAIZ / "data" / "coyuntura.db").exists():
    sys.exit("[ERROR] No existe data/coyuntura.db. Ejecuta primero: python src/carga_db.py --hasta 2026-10-31")

PY = sys.executable
for nb in ["01_coyuntura_y_relaciones", "02_modelos_y_pronostico"]:
    correr(f"Notebook {nb} (puede tardar 1-2 minutos)",
           [PY, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
            "--ExecutePreprocessor.kernel_name=python3", "--ExecutePreprocessor.timeout=1800",
            f"notebooks/{nb}.ipynb"])
correr("Dashboard", [PY, "src/dashboard.py"])
correr("Informe PDF", [PY, "reports/generar_informe.py"])
correr("Presentación PPTX", [PY, "reports/generar_presentacion.py"])
print("\nListo. Resultados en reports/resultados/, figuras en reports/figuras/, dashboard en dashboard/ y documentos en docs/.")
