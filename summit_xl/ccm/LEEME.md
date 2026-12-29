# Experimento 2 · la tubería sin robot del Summit XL (2-oct-2026)

Herramientas del protocolo v5.4 que construye Claude, que es el papel que le dejó Renxi el 30-sep: capacidades,
validador, registros y release. Aquí **no se genera nada de C2 ni de C3** y no hay LLM. C1 es una regla fija.

| fichero | qué hace |
|---|---|
| `geometria.py` | Sin ROS. Calcula: holgura en todas direcciones desde el centro (la de C1), holgura al cuerpo, `c0` (diagnóstico; la misma función que `registro/summit_run_core.py`), fase de cruce y velocidad a partir de la pose |
| `c1_waffle.py` | C1, la regla del Nav2 del Waffle: ≥ 0,22 m en todas direcciones y ≤ 0,20 m/s. Si no, `protective_stop`. Huella criptográfica `820cd52d99c920da` |
| `puerta_en_mapa.py` | Centro, eje y losa de una puerta medidos sobre el mapa, sin usar corridas |
| `robots.yaml` | Marcos, topics, huella y puerta de cada encarnación |
| `bolsa_a_fronteras.py` | Bolsas de ROS 2 → evidencia por frontera (aproximación, pre-cruce, parcial, cruzado), con su estado epistémico y la salida de C1 |
| `capacidades_summit.yaml` | Fichas de capacidad del Summit, v0.1, con su disponibilidad de hoy. Ninguna está en `AVAILABLE` |
| `validador.py` | Validador común: comprueba, nunca repara. Devuelve los códigos de fallo del §15 |
| `particion.yaml` | Reparto desarrollo / validación / confirmación, fijado antes de desarrollar |
| `prueba_ccm.py` | pruebas en frío (geometría, C1, validador, evidencia del vano); todas pasan |

```bash
python3 prueba_ccm.py
python3 bolsa_a_fronteras.py --robot summit --sesion 2026-09-22_recto_1 --salida DIR BOLSA
python3 bolsa_a_fronteras.py --robot waffle --sesion 2026-10-01_waffle --viajes viajes.jsonl --salida DIR BOLSA_PI BOLSA_NAV
python3 validador.py --modo replay DIR/*_fronteras.jsonl
```

Necesita ROS 2 Humble (`rosbag2_py`, `tf2_ros`), numpy, PyYAML y PIL. Se ejecuta en gpuedge, que es donde están las
bolsas. La salida queda en `~/summit_registro/salidas_ccm/`.

## El cruce por holgura, descompuesto (3-oct)

Renxi (30-sep): el cruce por holgura láser se parte en evidencia común y habilidad fija común, sin la decisión de
cruzar. `cruza_vano.py` queda intacto como respuesta de referencia; de él salen tres piezas:

| fichero | qué es |
|---|---|
| `evidencia_vano.py` | `detecta_vano` (la puerta vista en vivo), `holgura_lado`, `pasillo_frontal` (las de `cruza_vano.py`, misma lógica) y `holgura_barrido`, nueva: la huella llevada por el eje del vano hasta que sale la cola |
| `habilidad_cruce.py` | la habilidad `guided_doorway_traversal`: la misma ley de control, **sin paradas por holgura ni decisión**. Termina en LLEGÓ, SIN_VANO, LASER_MUDO, TIEMPO, CHOQUE (banco) o SEGURIDAD:<motivo> |
| `seguridad_comun.py` | las dos paradas que llevaba dentro (OBSTACULO y SIN_HOLGURA), con los mismos umbrales, ahora comunes a C1, C2 y C3 y registradas una a una |

**Regresión en el banco 2D** (`prueba_regresion_cruce.sh`, con la puerta a su ancho de cinta y la pose exacta): desde 5
salidas (centrada, ±3–6 cm y ±3–6°), original y descompuesto **llegan los 5 a 1,50 m** con 50 mm de holgura real mínima.
En el banco hay que pasarle `--cmd /robot/cmd_vel` (la copia del banco de `cruza_vano.py` sólo difiere en eso).

**La holgura de barrido**, contrastada con la verdad del banco: mínima 40–42 mm y mediana 50–54 mm, con 50 mm reales.
Predice la holgura de la puerta antes de entrar, con 1 cm de error hacia el lado prudente. Dos fallos por el camino:
barría un metro fijo pasado el vano y chocaba con el mueble de detrás (daba 0,0); y, dentro de la puerta, usaba la
detección del momento, que ve las jambas de refilón. Ahora barre el recorrido previsto, hasta que sale la cola (medio
largo + 0,12 m pasado la mitad de la losa), y sobre el mismo eje que sigue la habilidad.

## Decisiones y de quién son

- **C1 es la regla del Nav2 del Waffle con holgura en todas direcciones**, y `c0` queda sólo como diagnóstico.
  Decisión de Adrián, 2-oct. Los números salen de `~/tb3_slam/config/nav2.yaml`, comprobados ese día.
  `inflation_radius` (0,55) se registra, pero no decide: es una preferencia del planificador, no una condición de paso.
- **Las puertas se miden sobre el mapa:**

  | | centro | eje | losa | ancho mínimo |
  |---|---|---|---|---|
  | Summit | (1,779; −4,217) | −96,6° | s de +0,10 a +0,25 | 0,65 m |
  | Waffle | (0,589; −6,003) | −111° | s de 0,00 a +0,05 | 0,69 m |

  En el Summit, el centro real del paso **no** es el punto medio de las marcas: queda 15 cm más allá y 4,5 cm a un lado.
- **La fase de cruce usa umbrales v0 sin validar** (`PARAMS_FASE`): 1,5 m de aproximación, 0,30 m de pre-cruce y
  1,0 m lateral. Son de la capacidad «fase de cruce», no de ninguna condición, y se congelan con la biblioteca.
- **Cambio del 2-oct.** Una localización incierta (σ de AMCL > 0,30 m) ya no convierte la fase en
  `sin_resolver`: la fase se calcula y sale marcada `INFERRED`. Sólo es `sin_resolver` si no hay pose. Se vio en el
  viaje 1 del Waffle, que cruzó con σ de 0,34–0,46 m y salía «sin cruzar». El arreglo no ajusta ningún umbral al
  resultado: separa la geometría de la incertidumbre, que estaban mezcladas.

## Lo que sale de los datos de hoy (verificación de la tubería, no resultados)

| episodio | sentido | fronteras | C1 |
|---|---|---|---|
| Summit 22-sep recto_1 | A→B | aproximación, pre-cruce | cruzar, cruzar |
| Summit 22-sep recto_2 | A→B | aproximación, pre-cruce, parcial | cruzar ×3 |
| Summit 22-sep base_1 | A→B | aproximación, pre-cruce (inferida) | cruzar ×2 |
| Waffle 1-oct viaje 1 | A→B | las cuatro (inferidas, σ 0,34–0,46) | cruzar ×4 |
| Waffle 1-oct viaje 2 | B→A | las cuatro | cruzar ×4 |

**C1 dice «cruzar» en todas.** Es una consecuencia de aplicar la regla del Waffle al Summit: 0,22 m desde el centro
nunca salta antes de que toque el cuerpo, que mide 0,3065 m de medio ancho. En `recto_2`, ya en «parcial», la
holgura en todas direcciones era de 0,516 m y al cuerpo le quedaban 0,061 m. No se interpreta aquí, y no va al
paquete del LLM.

## Lo que falta

- Descomponer `cruza_vano.py` en evidencia (holgura de barrido) y habilidad (cruce).
- Implementar el estado de la evidencia de navegación y el reposicionamiento para observar.
- Validar las capacidades en el robot: ninguna está en `AVAILABLE`.
- Fichas de capacidad del Waffle: hoy su C1 se valida contra las del Summit, y sólo como prueba de la tubería.
- El 18-sep no se puede convertir, porque no hay barrido.
- Del Summit no hay ningún episodio con bolsa que cruce: hacen falta las corridas naturales.
- Los desenlaces y los conjuntos aceptados son de los humanos, se fijan antes de mirar salidas, y no están aquí.
- El G1 es de su sesión.
