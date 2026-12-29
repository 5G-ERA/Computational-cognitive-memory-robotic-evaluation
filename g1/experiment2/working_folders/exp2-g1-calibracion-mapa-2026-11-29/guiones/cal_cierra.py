#!/usr/bin/env python3
"""[PROPUESTA] paso 5: completa calibracion_mapa_g1.json con las dos vías, el sentido, la medida con cinta y el recuento de
decisiones. Sólo lee y escribe en mi carpeta."""
import json, sys
sys.dont_write_bytecode = True
A = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
c = json.load(open(A + "/calibracion_mapa_g1.json")); R = json.load(open(A + "/salidas/resumen_decisiones.json")); P = json.load(open(A + "/salidas/pared.json"))
nb = [v["normal_hacia_B"] for k, v in P.items() if k != "summit"]
c["origen_a_lo_largo_del_eje_dos_vias"] = dict(
    magnitud="cuánto queda la cara de entrada del marco hacia A desde DOOR_C, por el eje de la pila (m)",
    via_i_codigo_mas_grosor=dict(valor=[0.075, 0.10], fuente="[C] g1_goto.py:234-235, «centro del vano» tomado como centro del grosor + [M] grosor 0,15-0,20 m en el mapa del Summit"),
    via_ii_cortes=dict(casado_de_celdas=dict(valor=0.43, entre_variantes=[0.41, 0.53], fuente="[M] guiones/cal_registro.py"),
                       c0_desde_A=dict(valor=[0.25, 0.53], fuente="[M] celdas que dan c0 en 6 de 11 cortes A→B: son jambas, a 0,47-0,79 m del robot"),
                       camara_desde_A=dict(valor=0.32, fuente="[M] cruce de las 11 visuales del primer door_vis; residuo 0,18 m: débil")),
    diferencia_m=0.33, me_quedo_con="vía ii (casado de celdas)",
    explicacion="[H] DOOR_C es el centro del conjunto marco + paso de detrás: en el mapa del Summit ese centro está en d = -0,44, l = -0,19; DOOR_C calibrado cae en d = -0,395, l = -0,17")
c["eje_dos_vias"] = dict(casado_deg=c["sentidos"]["AB"]["eje_psi_deg"], recta_a_la_pared_en_las_celdas_del_G1_deg=[round(min(nb), 1), round(max(nb), 1)],
                         pila_deg=135.0, pared_en_el_mapa_del_Summit_desvio_deg=round(P["summit"]["desvio_deg"], 1), fuente="[M] guiones/cal_registro.py y guiones/cal_pared.py")
c["correspondencia_de_sentido"] = dict(sentido_del_Summit="A→B del G1", fuente="[M] casado: coste 0,093 m como A→B frente a 0,153 m como B→A; un solo mínimo en los 360°; igual en 8 variantes",
                                       papeles="[C] los tres papeles nombrados en el encargo no lo dicen",
                                       lo_cerraria="que alguien diga de qué sala sale el Summit: debe ser el lado A del G1, el que no tiene el paso detrás de la puerta",
                                       aviso="B→A no tiene pareja en el Summit: no cruzó en ese sentido en simulación")
c["medida_con_cinta"] = dict(que="desde la cara del marco que mira al lado A, en perpendicular a la pared, hasta donde acaba el murete del lado B (donde el paso se abre)",
                             se_espera_m=[0.95, 1.00], fuente="[M] mapa de Nav2 del Summit: borde de entrada en d = +0,035; final del paso en d = -0,915 a -0,965",
                             que_confirma="la explicación (DOOR_C es el centro de marco + paso: mitad 0,48-0,50 m; la calibración lo pone a 0,43 m ±0,10), no la posición",
                             limite="sin robot no se puede atar el mapa del G1 al suelo")
c["decisiones_solo_la_pose"] = {k: dict(n=v["n"], central_bajo_medio_alto=v["central_bajo_medio_alto"], horquilla=v["horquilla"], objetivos=v["objetivos"],
                                        motivos=v["motivos"], dentro_rango_central=v["dentro_rango_central"]) for k, v in R.items()}
c["depende_del_cuerpo_no_fijado"] = ["dónde debe pararse el G1 y a qué distancia", "qué punto del cuerpo es su (x, y) y con cuál del Summit se compara", "holguras",
                                     "rangos, ventanas y tolerancias de las políticas", "si un acercamiento como el de B→A puede juzgarse con políticas hechas para el otro sentido"]
json.dump(c, open(A + "/calibracion_mapa_g1.json", "w"), indent=1, ensure_ascii=False)
print("calibracion_mapa_g1.json: claves", sorted(c))
# números redondos en la fuente de la duda
Rg = json.load(open(A + "/salidas/registro_mapas.json"))["base"]["sensibilidad_10pct"]
c["duda"]["banda_del_10_por_ciento"] = {k: [round(v[0], 2), round(v[1], 2)] for k, v in Rg.items()}
c["duda"]["fuente"] = "[M] cuánto se puede mover cada componente sin que el coste del casado suba más de un 10 % (ver banda_del_10_por_ciento) y recorrido entre 8 variantes de celdas"
json.dump(c, open(A + "/calibracion_mapa_g1.json", "w"), indent=1, ensure_ascii=False)
print("duda:", json.dumps(c["duda"], ensure_ascii=False)[:420])
