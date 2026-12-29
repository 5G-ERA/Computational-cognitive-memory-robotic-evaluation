"""Ronda 3 · piezas comunes de la maquinaria (contrato maquinaria/CONTRATO_INTERFACES.md) · 3-dic-2026.

Sin modelos ni red; /usr/bin/python3 -I con la biblioteca estándar, salvo dos: admision.py d2b, que usa el conversor de eventos
y con él numpy, y suficiencia_validez.py (numpy y scipy), que suficiencia_v1.suficiencia() importa al calcular: la cota R0 corre
con el venv c25 (M-D de la recomprobación).

  entradas     las entradas de personas (v1, clases, capacidades, c_TB, θ), los parámetros del contrato y los sentidos de los
               umbrales, como datos; el paquete de la TurtleBot v2; el ancla del preregistro
  condiciones  el lenguaje de condiciones: COND_Z (liberación) y COND_LECT (calibración), copiado de llm_comun.py
  esquemas     validadores de la liberación, la calibración (con su comprobación (a) y la familia de umbrales de M4),
               decision_c3, decision_c2 y las salidas de S1 (con el acuerdo obligatorio con TB y con S1) y S3
  tipo         v2 es una revisión heredada de v1
  base         la base de una frontera para C3 (fuera de validez, todos los roles sin resolver)
  puerta       la puerta de decision_c3 (dominio del objetivo y margen ≥ la tolerancia de colocación)
  dominio      el dominio del objetivo de «Target» (dominio_objetivo.json, con sus dos aprobaciones), común a C2 y C3
  objetivos    ¿deja la calibración de S3 algún objetivo admisible? (G-A), con los canales del G1 en cada pose de la rejilla
               del dominio (rejilla_objetivo_g1.json, que escribe runtime/genera_rejilla_objetivo.py), cuya procedencia compara
               con el despliegue y el acta al cargarla (L1 de la recomprobación 3)
  atribucion   la regla escrita de atribución (condición 4 de Renxi) y la regla del primer intento (un I4 no cuenta como
               intento: T5)
  acuerdo      el acuerdo de la Prop. 1(a): obligatorio en TB, informado en S1 y S3
  consenso     estructura k de n, partición con mayoría en ≥ 90 % de los eventos, medoide y el gancho de E1
  admision     (d) prospectiva con su auditoría; (d) retrospectiva con «a preparar»; dentro de la muestra de S1; D2-B de un
               solo uso y fuera de muestra
  conflicto    la prueba de conflicto en S1 bajo v1
  suficiencia_v1  ¿basta v1 en S1? la cota sin modelo (R0) en la familia de umbrales que la puerta admite para v1, con
               umbrales exactos (con y sin auditoría, y con un umbral común a los dos lados)
  suficiencia_validez  la misma cota con la validez que admite la puerta (las covarianzas), por un MILP exacto (scipy)

Se usan de dos maneras, sin mezclarlas en el mismo proceso: con maquinaria/ en sys.path, «from comun import base»;
o con maquinaria/comun en sys.path, «import base».
"""
