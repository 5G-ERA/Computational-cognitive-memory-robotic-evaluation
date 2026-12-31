# Enmienda 4 · los 46 runs restantes de septiembre y el alineado agresivo

## Parte 1 · reglas, escritas el 2026-12-06 13:19:20 CET, ANTES de abrir el contenido de los 46 runs

Origen: segundo mensaje del coordinador del 6-dic. Los 46 runs de septiembre que quedaban en gpuedge se copiaron ya
(`scp`, sólo lectura; sha256 en `runs_gpuedge_sep_SHA256SUMS.txt`), pero hasta aquí sólo se conoce su nombre y su
tamaño. Lo que sigue se aplica a todos y no depende de ningún desenlace.

**R4.1 · Corte.** El instante de alineado acepta el prefijo del modo agresivo. Es el último tic del primer tramo cuya
fase, quitado un «AGR-» inicial, es ENG-AL., y cuya fase siguiente, quitado el prefijo, empieza por ENG pero no por
ENG-AL. Se aplica a todos los runs. El 18-nov sigue siendo el tic congelado (door_frozen). Para el 11 y el 17-nov siguen
los registros de corte de la sesión: en sus runs no hay ningún AGR-ENG-AL. antes del tic que usaron, comprobado.

**R4.2 · Qué run es un intento.** Ha de cumplir todo esto:
- es real (sim_id vacío y env distinto de sim) y del esquema g1_goto_run/v1;
- el robot se movió (path_m > 0 y con muestras);
- el arranque y la meta están a lados opuestos de la puerta (proyección sobre el eje de la pila, 135°, por su centro,
  como hace door_engage).

Si no, va a EXCLUIDOS con su motivo: simulado, no se movió, o no es un cruce.

**R4.3 · Desenlace.**
- El result del run y sus eventos door_crossed*, y summary.collisions para el detector.
- Los contactos salen de las notas del operador (notas_operador.json), emparejadas por la etiqueta (arm) del run. Con la
  reconciliación que dejó la sesión, si la hay.
- Sin nota del operador, juicio_humano = «no registrado» y rige la regla literal del §2, como en el resto de la tabla.

**R4.4 · Luz.**
1. Manda la palabra, en este orden:
   - la nota de esa pierna;
   - una etiqueta que la diga (LIT, DARK, ROOMLIT, BDARK…);
   - la declaración de sesión que la cubra (E2.1).

   Las que ya existen y cubren runs nuevos:
   - 10-sep: la demostración con el despacho apagado, hasta la búsqueda de luz.
   - 3-sep: la nota «Puerta abierta del todo y declarada antes de empezar; todas las luces encendidas», apuntada bajo el
     último run pero que dice que se declaró antes de empezar. Cubre toda la sesión.
   - 7-sep: PLAIN_ROOMLIT_1 («luces de sala») y PLAIN_BDARK_1 («B dark … lab lit»).
2. Sin palabra, el número: illum_b en el instante de R4.1.
3. Sin instante, la mediana de illum_b de la pierna, que es como las sesiones dan la luma de una pierna.
4. Sin illum_b, el intento se excluye.

**R4.5 · Atribuible y etiquetas.** Las mismas reglas que el resto de la tabla.

**R4.6 · Sin agregados.** No se calcula ni se mira ningún agregado (Q, conflictos, tasas, recuentos por luz, por bin o
por clase). Sólo se cuentan eventos, eventos por luz y campos que faltan.

## Parte 2 · qué cambió, escrita el 2026-12-06 13:24:52 CET, después de aplicar la parte 1

**Runs.** Se copiaron los 46 que faltaban. Con `20260907_171335`, que ya estaba, son 47 sin evento. R4.2 los
reparte así:
- **33 son intentos reales de cruce y entran:**
  - 2-sep: 7
  - 4-sep: 6
  - 7-sep: 2
  - 10-sep: 7
  - 18-sep: 2
  - 22-sep: 9
- **13 son del gemelo** (`env=sim`, `sim_id=lab_v1`): los 6 de la mañana del 2-sep y los 7 del 3-sep. El 3-sep no hubo
  sesión física, y la primera versión de EXCLUIDOS se equivocaba al tratar 103150 como real.
- **1 no se movió:** 22-sep 161636.
- FASE1_r6 del 18-sep no tiene fichero.

**Luz de los 33 nuevos.**
- Por palabra (R1 y E2.1):
  - 2-sep, sus etiquetas CAL_LIT_1, CAL_LIT_2 y BASE_LIT_REF;
  - 7-sep, PLAIN_ROOMLIT_1 y la nota de PLAIN_BDARK_1;
  - 10-sep, la declaración del despacho apagado.
- Por número (R4.4): 4-sep, 18-sep y 22-sep, con illum_b en el instante o, sin instante, la mediana de la pierna.

**Contactos de los nuevos.** Salen de las notas, emparejadas por arm:
- 2-sep: 152052 y 153343;
- 4-sep: 144641, 144938, 150523 y 153328. A 153328 le toca la segunda nota de GATE_OFF_AB, apuntada bajo 150523; se
  atribuye por orden y sentido, con aviso;
- 22-sep: CALIB_r1 a r4.

El resto queda sin juicio humano y rige la regla literal.

**Corte con AGR-.** Cinco eventos tienen el instante en modo agresivo:
- 144604, 153156 (pierna 8) y 115938 (JULVIS_r1c), que ganan lecturas;
- 153328 y 161655, dos de los nuevos.

Comparada la tabla campo a campo con la versión anterior (sha b2c432fb…), en los 103 eventos que ya estaban sólo cambian
las lecturas de esos tres, más el luz_numero de 153156, que ahora es el del instante. Ninguna luz, y, cruce, detector ni
atribuible cambia.

**Etiquetas.** En septiembre la etiqueta es ahora el arm del run, con aviso donde la mía difería. Corrige un error mío:
153820 del 2-sep es CAL_LIT_1, no «bloque B (BASE_LIT_REF)». Su luz no cambia.

**Sin agregados.** No se ha calculado ni mirado ningún agregado: ni Q, ni conflictos, ni tasas, ni recuentos por luz, por
bin o por clase. Los únicos recuentos son eventos, eventos por luz (los pide el coordinador) y campos que faltan. Como en
las versiones anteriores, para etiquetar cada evento se ven sus desenlaces uno a uno.

**Resultado:** 136 eventos (89 adequate, 47 inadequate); 14 sin lecturas.
