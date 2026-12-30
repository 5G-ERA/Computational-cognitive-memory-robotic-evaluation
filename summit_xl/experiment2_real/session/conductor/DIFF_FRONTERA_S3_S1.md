# Frontera S3 (G1) ↔ frontera S1 (Summit) · plantilla contra plantilla

17-dic-2026. Sólo texto nuestro: ninguna respuesta de modelo. El diff línea a línea está en `DIFF_FRONTERA_S3_S1.diff`
(lo escribe `haz_plantillas_s1.py`, que hace sustituciones exactas y contadas sobre las plantillas de la maquinaria; las de
frontera son idénticas en los dos brazos). Las plantillas nuevas están en `plantillas_s1/`.

## Los ocho cambios de texto (todo lo demás, byte a byte igual)

| # | Dónde | Frontera S3 (G1) | Frontera S1 (Summit) |
|---|---|---|---|
| 1 | C3 sistema, l.1 | The robot is a Unitree G1 in a Gazebo twin of the laboratory (class S3). | The robot is a Summit XL in the laboratory (class S1). |
| 2 | C3 sistema, l.11 («At the target…») | its localisation covariance is the declared one, and its clearances are recomputed at that pose; | its localisation covariance is that of the current state, its clearances are recomputed at that pose, and laser_min_m has no value there; |
| 3 | C3 usuario, l.4 | Calibration of class S3 in force | Calibration of class S1 in force |
| 4 | C3 usuario, l.7 | Variables of class S3: | Variables of class S1: |
| 5 | C2 sistema, l.1 | (la misma frase del robot que el nº 1) | (la misma que el nº 1) |
| 6 | C2 sistema, l.10 | the labelled events of class S1 and of class S3, in one table; … what people declared about each class and about the capabilities of each body; | the labelled events of class S1, in one table; … what people declared about the class and about the capabilities of its body; |
| 7 | C2 usuario, l.7 | Capabilities of each body, as declared by people: | Capabilities of the body, as declared by people: |
| 8 | C2 usuario, l.15 | Current state of the robot (class S3, decision point … | Current state of the robot (class S1, decision point … |

## Lo que cambia en los DATOS que rellenan los huecos (lo hace `mensaje_s1.py`, con las funciones de `construye.py`)

| Hueco | Frontera S3 | Frontera S1 |
|---|---|---|
| C3 · calibración | la c_G1 congelada (clase S3) | la c_S1 congelada del brazo (clase S1) |
| C3 · variables y diccionario | las de S3 (sin láser) | las 12 de S1 (`VARIABLES_CLASE["S1"]`, con `laser_min_m`) |
| C3 · margen | `margen_texto("S3")` | `margen_texto("S1")` — hoy el mismo texto: d 0.02 m, l 0.02 m, theta_deg 2 degrees |
| C3 · liberación v2, dominio del objetivo, gramáticas, base | igual | igual |
| C2 · tabla de eventos | S1 (318) y S3 (20) | **sólo S1 (318)** |
| C2 · declaración y capacidades | las de S1 y las de S3 | **sólo las de S1** (texto de las personas, literal) |
| C2 · definiciones, atribución, estado | igual | igual |

## Tres cosas que tiene que mirar Adrián (2 minutos)

1. **La frase del robot (nº 1 y 5).** Dice «a Summit XL in the laboratory (class S1)». No dice «real» ni «simulation». La
   declaración de clase S1 que escribieron las personas («S1 · Summit XL, 2D kinematic simulation of the laboratory (Nav2)…
   minimum laser range (simulated)…») sí va, literal, dentro del mensaje de C2. Alternativa: «a real Summit XL». No la he
   puesto porque decide qué se le cuenta al modelo.
2. **C2 recibe sólo lo de S1 (nº 6).** En la frontera del G1 recibía S1 y S3 porque el G1 ya tenía sus 20 eventos. Aquí C3
   trabaja con v2 y c_S1, que salen sólo de los 318 eventos de S1, así que a C2 le doy lo mismo. Se cambia en una línea
   (`CLASES_C2` en `mensaje_s1.py`) y entra en la huella del montaje.
3. **«At the target» (nº 2).** Es lo que hace el bucle congelado (`canales_en`): en el objetivo pone velocidades 0, las
   holguras recalculadas, la covarianza del estado actual y **ningún láser**. En el G1 no había láser; aquí hay que decirlo.

## Dos avisos que no son de texto

- En C2 queda **una** mención de «S3»: la frase de atribución de las personas («In S1 and S3, no failure is marked
  attributable.»). Es texto suyo, literal; no lo he tocado.
- **El láser en el objetivo.** La c_S1 congelada del brazo Kimi nombra `laser_min_m` 1 vez; la del brazo Opus, 0 (recuento
  por código, sin abrirlas). En un objetivo el láser no tiene valor, así que en el brazo Kimi la puerta podría rechazar
  los `Target` por eso. No lo he medido: se ve en el ensayo, y qué hacer lo deciden las personas.

## El escáner

Es el mismo `comprueba_mensajes.py`, sin tocar. Los dos tipos nuevos se dan de alta en memoria: `c2_frontera_s1` lleva las
40 reglas fijas de `c2_frontera`; `c3_frontera_s1` lleva las de `c3_frontera` **menos tres** (`summit_palabras`,
`summit_318`, `summit_numeros`), que prohíben nombrar al Summit en los mensajes del G1 y aquí el cuerpo es el Summit. Las
reglas que salen de los datos (nombres que añade v2, texto libre y números de la salida de S1) se aplican igual.
