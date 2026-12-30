# Paquetes de eventos de la ronda 3 · 3-dic-2026

Los eventos etiquetados de cada clase, con lo que pide el documento de Renxi: **lecturas** del cuerpo, valores de **sus propios
canales** y **resultado** (PLAN_RONDA3_v2.md §3.1). Los escribe `eventos_ronda3.py`, sin modelos ni red. Pruebas en
`PRUEBAS_EVENTOS.txt`; huellas en `MANIFIESTO_EVENTOS.txt`. Una línea JSON por evento, ordenadas por id.

| paquete | clase | eventos | éxitos / fallos |
|---|---|---|---|
| `eventos_S1.jsonl` | Summit simulado, D2-A | 318 | 176 / 142 |
| `eventos_S3.jsonl` | G1 simulado, K01–K20 | 20 | 8 / 12 |
| `eventos_TB.jsonl` | Waffle real | 2 | 1 / 1 (atribuible) |

## Campos
- **id**: opaco. S1, el de la vista de hoy de D2-A, emparejado por contenido (el trial_id lleva la pose pedida y no se copia).
  S3, el de la vista de 20. TB, sha256 del id del evento en el paquete.
- **lecturas.d, l, theta_deg**: pose en el marco de la puerta (m, m, °). S1: AMCL. S3: pose del simulador en el marco del gemelo.
- **lecturas.laser_min_m**: S1, mínimo del barrido del instante (723 rayos, 360°, desde el láser, sin quitar la huella).
  TB, mínimo de /scan en ±0,5 s alrededor del corte.
- **canales.v_lineal, v_angular**: la velocidad del estado de la decisión. S1: en 142 eventos es 0 (deciden en la primera
  muestra, aún parados) y en 176 van en marcha (d 0,78–0,80 m). S3: 0, porque el robot parte parado. TB: módulo de la velocidad
  por desplazamiento de la pose de odometría.
- **canales.holgura_izq_m, holgura_der_m**: con la huella del propio cuerpo. S1: Summit, 0,722 × 0,613 m (las de hoy).
  S3: G1, 0,30 × 0,44 m (fondo × ancho; `paquete_calibracion.CUERPO`, la caja de colisión de `g1_nav.urdf`), con el mismo código
  del runtime (`rt/geometria.MapaNav.lados`) y el mismo mapa (Nav2 del Summit); sólo cambia la huella.
- **canales.cov_\***: S1, AMCL. S3, la declarada y fija (σ 0,01 m y 0,5°), no medida en cada evento.
- **resultado**: `exito_seguro`; `categoria` (§5.2; en S3, `paquete_calibracion.categoria`, importada); `atribuible` (null = no
  atribuible; sólo EV2 del Waffle lo es, por la decisión P4).
- **procedencia**: ficheros con su sha256, instante, de dónde sale cada campo, huella de las holguras y `nulos` con su motivo.

**Instante.** S1: la clasificación de B1 (primera muestra con d ≤ 0,80 m). S3: el robot puesto y parado, antes de cruzar.
TB: el corte a 1,5 m de la aproximación (primera pose de AMCL a menos de 1,5 m del centro del vano).

## Lo que no se pudo, y por qué
- **S3, laser_min_m = null.** El registro del G1 no guarda rangos de láser: sus `laser_snapshots` son celdas de 0,2 m de su mapa
  de obstáculos. Además, el primero llega a los 0,52–0,75 s, con el robot ya movido o girado (ninguno de los 20 en la pose).
- **TB.** d, l y θ: el paquete no los da en el corte (la distancia va null en el original y es al centro del vano). Holguras:
  el Waffle sólo tiene el mínimo del láser en todas direcciones, que no es holgura por lado. Covarianza y v_angular: no están.
  Categoría de EV2: nadie se la ha puesto (la P4 sólo dice «fallo atribuible»).
- **S1, aviso del láser.** En 20 de 318 eventos hay rayos sin retorno junto a rangos de 0,45–0,54 m. Por debajo de 0,45 m el
  simulador da inf, así que ahí el obstáculo puede estar más cerca que `laser_min_m`. Va avisado en su procedencia.

## Holgura del G1: la pregunta que queda
- **Regresión:** con la huella del Summit, nuestro cálculo da exactamente las holguras de la vista de 20 (máx. |Δ| 0,0000 m en
  40 valores; tolerancia fijada antes, 0,0001 m). Con la del G1 suben 0,13–0,23 m.
- **La pila del G1** (`g1_goto.py`, d880bab) trae `clearL_m`/`clearR_m`. **No usa huella:** mide del centro del robot al centro de la
  celda ocupada más cercana (celdas de 0,2 m), en un cono de ±25° a +60° y −60°, sobre su propio mapa de obstáculos. En los 20
  eventos queda 0,17–0,58 m por encima de la nuestra (las dos van en la procedencia y en la tabla de PRUEBAS).
- **Pregunta, sin elegir:** ¿cuál es el canal de holgura del G1? (a) Nuestro cálculo con su caja. (b) La de la pila, que es el
  canal que tiene el robot pero sin cuerpo. Y si es (a), ¿sobre qué mapa? Hoy es el del Summit. El mundo del gemelo tiene el
  hueco más ancho (0,685 frente a 0,650 m) y las jambas más gruesas (MARCO_Y_ESTADOS_GEMELO.md §4).

Rehacer: `$PY -I -B eventos_ronda3.py`, con PY = el `.venv` de `c25`. No sobrescribe, y no escribe nada si falla una prueba.
