# Regla de mapeo de la luz · fijada antes de mirar ningún desenlace

Escrita el 2026-12-06 12:09:41 CET por el agente que construye la tabla, ANTES de abrir el fichero de
notas del operador, los documentos de resultados por sesión o los campos result/collisions de ningún run.
De los runs sólo se han leído etiquetas de luz (arm, G1_SETUP); además el contrato visual congelado
(tasks/VISUAL_QUALITY_CONTRACT.md, sha256 0a3dba97729cdfee5a28fa526650a0c45c860dd6c613ee8b88e53aeaa0674d42).
Corrección de la misma mañana (hecha a las 12:09:58 CET, según date): sí se habían leído ya, por encargo, las fichas del vault del 27-ago,
del 2-sep, del 7-sep y del roce de manos, que traen desenlaces y alguna frase que cruza luz y contacto
(«ninguna pierna con luz buena ha cruzado sin tocar»). La regla no usa nada de eso.

1. Manda la palabra de la sesión, escrita en el momento (etiqueta arm del run, bitácora del operador,
   documento de resultados de la sesión). Se conserva literal en el campo luz_palabras.
   - inadequate: la sesión declara oscuridad en alguna de las dos salas que une el vano
     («DARK», «lights off», «a oscuras», «despacho a oscuras», «oficina apagada»…), incluido el
     estado mixto (una sala iluminada y la otra a oscuras): el cruce pasa por la sala oscura y el
     propio proyecto propuso escenificar así la condición oscura (ficha del 7-sep).
   - adequate: la sesión declara las luces encendidas sin oscuridad en ninguna de las dos salas
     («LIT», «BASE_LIT», «all lights on», «luz plena», «iluminado»).
2. Si la sesión sólo registró un número de luma (illum, EMA del contrato) para esa pierna y ninguna
   palabra: umbral del contrato congelado, illum <= 99 -> inadequate (oscuro), illum > 99 -> adequate
   (iluminado). Si la sesión da un intervalo de luma para la pierna y el intervalo cruza 99, la luz
   NO se mapea por número: luz = null salvo que haya palabra (regla 1), y el intento se excluye por
   luz no mapeable si no la hay.
3. Etiquetas que no hablan de luz (GATE, SHAKE, CAL, CTR2, SHAKEDOWN…) no son registro de luz.
4. Sin palabra ni número de luz registrado en el momento -> el intento se excluye (§1 del plan).
5. Un número o una palabra escrita DESPUÉS de la sesión (ficha, revisión posterior) no es registro en el
   momento salvo que cite el valor grabado en el run o en la bitácora de ese día; si lo cita, la fuente
   es la ficha y se dice.
