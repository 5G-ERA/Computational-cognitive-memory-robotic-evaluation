# Ronda 3 · tamaño de los mensajes al modelo · 3-dic-2026 (con la tabla comprimida)

**Qué es.** Cuánto ocupa cada mensaje montado, en caracteres y en tokens estimados, frente a la reserva de entrada de
**24 000 tokens por llamada** que fija `tope.json` (`precios_pesimistas.tokens_entrada_max_por_llamada`). Ese fichero
sólo se ha leído. Las cifras salen de `comprueba_mensajes.py --muestras` (`muestras/tokens.json` e
`INFORME_COMPRUEBA.txt`).

**Con qué se midió.**
- Los eventos son los reales de `eventos/`, que son de desarrollo.
- La prueba de suficiencia de v1 (el disparo de la revisión) es la de `comun/suficiencia_v1.py`, y la de conflicto, la
  de `comun/conflicto.py` (huella b9ea52b9…). Las dos van sobre los eventos de S1.
- La v2, las calibraciones y las peticiones son SINTÉTICAS. Antes de usarse, pasan por los validadores de
  `comun/esquemas.py`.

## Lo que se ha aplicado (orden de la coordinación, 3-dic), sin quitar ningún evento

- **Ids cortos:** `s001`…`s318` en S1 y `g001`…`g020` en S3, en el orden del fichero de eventos.
  - `construye.tabla_ids` da la equivalencia, y su huella va en `procedencia.ids_cortos` de cada mensaje.
  - El modelo citará ids cortos en su evidencia, y `comun/esquemas.py` exige los de verdad. Por eso la salida pasa
    antes por `construye.traduce_evidencia(salida, clase)`. Probado con las muestras: sin traducir, el validador la
    rechaza (`evidencia_evento_desconocido`); traducida, pasa.
- **Una tabla por clase, y fuera de sus filas las columnas que valen lo mismo en toda la tabla.** Se dicen una vez, en
  la cabecera de la tabla, con su valor exacto:
  - en S1: `clase` y `atribuible`;
  - en S3: también el láser (vacío), las dos velocidades (0) y las cuatro covarianzas (declaradas).
- **Números redondeados a 4 decimales, sin ceros a la derecha.** Lo dice la cabecera de cada tabla. Al pie de la
  letra, «4 decimales fijos» con ceros («0.0000», «-2.5400») cuesta MÁS: la tabla de S1 pasa de 18 568 a 20 666 tokens,
  y el mensaje de S1 se quedaría en 24 975, por encima de 24 000. Por eso se redondea sin rellenar con ceros.
- **Igual para C2 y para C3:** cada tabla sale de una sola función (`construye.tabla_clase`). El escáner comprueba que
  el bloque de cada tabla es idéntico en los dos y que tiene todos sus eventos (318 y 20).

## Las cifras

| mensaje | caracteres | sistema | usuario | **total** | antes | margen frente a 24 000 | total + 10 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| `c3_s1` (revisión en S1) | 45 207 | 2 704 | 20 173 | **22 877** | 26 502 | **+1 123 (4,7 %)** | 25 165: no cabe |
| `c3_s3` (calibración del G1) | 13 740 | 2 049 | 1 644 | **3 693** | 4 566 | +20 307 (84,6 %) | 4 062 |
| `c3_frontera` (decisión de C3) | 11 413 | 1 829 | 1 074 | **2 903** | 2 873 | +21 097 (87,9 %) | 3 193 |
| `c2_frontera` (decisión de C2) | 35 594 | 424 | 20 398 | **20 822** | 25 532 | **+3 178 (13,2 %)** | 22 904 |

- **Los cuatro quedan por debajo de 24 000.**
  - C2 tiene un 13 % de margen, y cabe también con el 10 % de duda del método.
  - S1 tiene sólo un 4,7 % de margen. El bloque de suficiencia, que ahora es el disparo de la revisión, le suma unos
    390 tokens. Si el tokenizador de Kimi parte un 10 % peor que el estimado, S1 se pasaría (25 165). Lo dirá la
    primera llamada real (`llamada.tokens_in`).
  - Subir la reserva a 32 000 (unos 0,02 $ más por llamada) lo decide Adrián aparte.
- **Las tablas:** la de S1 tiene 318 filas, 15 columnas y 18 568 tokens (antes, 22 589); la de S3, 20 filas, 8 columnas
  y 511 tokens (antes, 1 430).
- **La frontera de C3 sube 30 tokens.** Ahora lleva la explicación de cómo se ejecuta un rol (`_acciones.txt`), que
  salió de S1 y de S3 y queda sólo aquí.
- **C2 paga su tabla en cada frontera.** Con la reserva de precio de `tope.json` (2,5 $ por millón de entrada), la
  entrada de una decisión de C2 sale por unos 0,052 $, y la de C3 por unos 0,007 $.
- **Si un reajuste añade eventos del G1, la tabla de S3 crece** unos 25 tokens por evento.

## Lo que se pierde al redondear

- **El modelo ve valores a 4 decimales, y la puerta, la comprobación (a) y el consenso calculan con los de verdad.**
  - En d, l, θ, holguras, láser y velocidades no cambia nada: ninguno tenía más de 4 decimales.
  - Las covarianzas de S1, que tenían 6, quedan con 1 o 2 cifras significativas (0,002753 pasa a 0,0028).
  - Un umbral del modelo puesto a menos de medio diezmilésimo de un valor podría dejar el evento al otro lado.
- **Las constantes de S3 se dicen exactas en la cabecera** (5e-05, 7.615435494667714e-05), no redondeadas: a 4
  decimales, 5e-05 saldría 0.0001.

## El método, porque no hay tokenizador de Kimi

- **Cómo se cuenta:**
  - el texto se parte como lo parten los tokenizadores BPE de la familia o200k: palabras con su espacio o su signo
    delante, números en grupos de hasta 3 cifras, rachas de signos y saltos de línea;
  - cada trozo cuenta 1 token;
  - una palabra de más de 8 letras cuenta `ceil(letras / 8)`.

  Está en `construye.estima_tokens`.
- **Contra qué se calibró:** contra la única medida real que hay. `tope.json` dice que el mensaje de C2 de la ronda 2
  midió **21 303 tokens con gpt-oss**. Ese mensaje se rehízo sólo para contarlo, sin abrir ningún mensaje preparado:
  con su propio código y los mismos 318 eventos (`comprueba_mensajes.calibra_tokens`). **Este método da 21 178: un
  −0,6 %.** La regla vieja (caracteres / 2,5 + 64) daba 15 755.
- **Lo que NO está comprobado:** que Kimi K2.5 parta igual. Se supone que es de la misma familia; por eso va el 10 % de
  margen.
