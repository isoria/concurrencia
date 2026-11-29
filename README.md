# Concurrencia acotada y latencia de agregación HTTP: estudio reproducible

Paquete de código, datos brutos, configuración DevOps y manuscrito IEEE correspondiente al estudio:

**Evaluación experimental de la concurrencia acotada para reducir la latencia de agregación de servicios HTTP en arquitecturas de software**

## Precisión de los resultados

- Los **270 tiempos son mediciones efectivamente cronometradas**, no valores calculados a partir de una fórmula ni muestras aleatorias inventadas.
- Los **servicios sí son simulados**: un servidor HTTP local espera 15 ms antes de devolver cada JSON; **no** se midió una plataforma cloud real ni tráfico de producción.
- La campaña se ejecutó en el host local el **23 de noviembre de 2026, hora de Perú** (24 de noviembre UTC), con Python 3.13.5, CPU disponibles: 5, demora upstream: 15 ms y backlog: 64.
- Hubo tres tamaños de petición (4, 8 y 16 servicios), tres configuraciones (S/P4/P8), 30 repeticiones por celda y 5 calentamientos excluidos por celda.
- Los percentiles se calculan con interpolación lineal; el p99 con 30 observaciones es solo descriptivo, no una certificación de latencia de cola.

## Resultado principal (16 servicios)

| Configuración | Mediana (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|
| S — secuencial, 1 trabajador | 256.683 | 261.215 | 262.196 |
| P4 — 4 trabajadores | 68.998 | 70.694 | 71.050 |
| P8 — 8 trabajadores | 38.578 | 41.636 | 42.952 |

La reducción relativa de medianas S→P4 es aproximadamente **73.1%**. Para S→P4, la mediana de 30 diferencias pareadas por bloque fue **187.963 ms** (IC bootstrap al 95%: **[187.397, 189.161] ms**; Wilcoxon unilateral con Holm p < 0.001). El umbral de diseño **p95 <= 90 ms** para 16 servicios se cumple en P4 y P8, no en S.

## Estructura

```text
article/articulo.tex            Manuscrito IEEEtran editable en LaTeX
article/articulo.pdf            PDF IEEE compilado
scripts/benchmark.py            Servidor simulado, agregador y mediciones crudas
scripts/analyze.py              Validación, cuantiles, pares, bootstrap y Wilcoxon-Holm
scripts/plot_results.py         Generador de figuras a partir de los CSV

data/measurements.csv           270 observaciones individuales

data/environment.json           Entorno, semilla, opciones y hora de ejecución
results/summary.csv             Estadísticos descriptivos
results/comparisons.csv         Contrastes pareados y tamaños del efecto
results/results.json            Resultados legibles por máquina
figures/*.pdf                   Figuras vectoriales incluidas en IEEE
figures/*.png                   Copias PNG para inspección

tests/test_smoke.py              Verificaciones funcionales de las 3 condiciones
.github/workflows/ci.yml        CI para pruebas y recálculo de estadísticas
Dockerfile                       Entorno reproducible (nuevas mediciones)
docker-compose.yml              Orquestación de una réplica por contenedor
requirements.txt                Versiones exactas de análisis
```

## Recalcular las estadísticas sin alterar los datos originales

Desde la raíz del repositorio y con Python 3.13:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/analyze.py --infile data/measurements.csv --outdir results
python scripts/plot_results.py
```

El recálculo produce `results/summary.csv`, `results/comparisons.csv`, `results/results.json`. Las cifras del manuscrito provienen de estos archivos, redondeadas para la tabla.

**Nota de entorno:** `scripts/analyze.py` depende de NumPy y SciPy; `scripts/benchmark.py` y `tests/test_smoke.py` usan únicamente la biblioteca estándar de Python.

## Repetir el experimento sin sobrescribir los 270 datos originales

```bash
python scripts/benchmark.py \
  --repetitions 30 --warmups 5 --sleep-ms 15 --seed 20261123 \
  --sizes 4 8 16 \
  --out data/nueva-campana.csv \
  --metadata data/nuevo-entorno.json

python scripts/analyze.py --infile data/nueva-campana.csv --outdir results/nueva-campana
```

La semilla controla el orden aleatorizado de la medición, **no fija la latencia**: las nuevas duraciones pueden cambiar. El servidor local con 64 conexiones en la cola de escucha está incluido en el script.

Una réplica opcional en contenedor puede realizarse con:

```bash
docker compose up --build
```

Esta ejecución generará resultados **diferentes** en `data/measurements_new.csv` y `results/new/`, ya que se trata de un entorno distinto al de la campaña documentada en el artículo.

## Integridad del CSV publicado

SHA-256 de `data/measurements.csv`:

```text
30095cedc4da7b78e66bb0553af0961d0b11d33d1075c17147ccf8b56ab19f79
```

Comprobación:

```bash
sha256sum data/measurements.csv
```

El archivo contiene una cabecera y **270 filas**, con una duración por bloque, tamaño y condición; no contiene promedios precomputados.

## Compilación IEEE

El artículo utiliza **IEEEtran**, formato conferencia a dos columnas, página A4. Requiere una distribución TeX Live con IEEEtran, Babel español, `booktabs`, `tabularx`, `amsmath`, `graphicx` e `hyperref`:

```bash
cd article
pdflatex -interaction=nonstopmode articulo.tex
pdflatex -interaction=nonstopmode articulo.tex
```

Para cambiar el autor, edite `\author{...}` en `article/articulo.tex` y compile de nuevo.

## Enlace público GitHub / GitLab

**Estado: pendiente de publicación.** Este paquete fue preparado como un directorio de repositorio, pero no se publicó en una cuenta ajena ni se inventó una URL. Para cumplir el requisito académico: cree un repositorio público, suba todo este contenido y reemplace en el artículo la mención «pendiente de publicación» por el enlace real antes de generar el PDF definitivo. Puede usar GitHub o GitLab; el CI proporcionado funciona directamente con GitHub Actions.

## Alcance científico y licencia de datos

Se autoriza compartir y reproducir los datos de esta campaña bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), con atribución al estudio; el código de ejemplo se puede adaptar bajo [MIT](https://opensource.org/license/mit/). Las marcas de tiempo y las duraciones son mediciones de un banco artificial de servicios locales y deben citarse con esa descripción, nunca como mediciones de producción.
