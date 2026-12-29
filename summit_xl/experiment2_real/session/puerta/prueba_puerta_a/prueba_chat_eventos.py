#!/usr/bin/env python3
# prueba_chat_eventos.py · 23-dic-2026 · pruebas de chat_eventos.py con chats DE PEGA (no toca el chat real ni la red).
#   /usr/bin/python3 -I -B prueba_chat_eventos.py
import os, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
LECTOR = os.path.join(os.path.dirname(AQUI), "chat_eventos.py")
TMP = os.path.join(AQUI, "tmp_chats")
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
GO = ("GO (motors settled, robot calm). Robot in A and NOT moving, hands off the gamepad, you at the emergency stop. Terminal 1:\n"
      "                    DECISION_ESPERA=720 bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2 1.11 2.22 3.33\n"
      "                ENTER when it asks. At \"2c) DECISIÓN EN LA PARADA\" tell me the run number (%s?) and \"not moving\".")

def chat(*mensajes):
    return "".join(f"{h}  {q}: {'' if q == 'CLAUDE' else ' '}{t}\n\n" for h, q, t in mensajes)

casos = []
def caso(nombre, texto, rc, motivo=None, ahora="17:10", extra=(), contiene=(), no_contiene=()):
    casos.append((nombre, texto, rc, motivo, ahora, list(extra), list(contiene), list(no_contiene)))

PIDE = ("16:50", "CLAUDE", "Natan: please drive the robot back to A with the gamepad and write \"robot in a\".")
caso("pasa: lo escribe tras mi petición", chat(PIDE, ("17:05", "NATAN", "robot in a")), 0)
caso("niega: nunca lo ha escrito", chat(PIDE, ("17:05", "NATAN", "hello")), 3, "natan_no_lo_ha_escrito")
caso("niega: caso T60 (un GO mío después y ningún «robot in a» nuevo)",
     chat(("16:00", "NATAN", "robot in a"), ("16:02", "CLAUDE", GO % "T59"), ("16:20", "NATAN", "t59 robot still"),
          ("16:25", "CLAUDE", "Do NOT drive back to A. Leave the robot where it is.")), 3, "hay_un_GO_mio_despues", ahora="16:30",
     contiene=["go_trav=T59"])
caso("niega: lo escribió hace 70 min", chat(("16:00", "NATAN", "robot in a")), 3, "lo_escribio_hace_demasiado")
caso("pasa: lo mismo sin límite de antigüedad", chat(("16:00", "NATAN", "robot in a")), 0, extra=["--max-min", "0"])
caso("niega: después avisa de que se movió", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "wait, it moved")), 3,
     "natan_escribe_otra_cosa_despues")
caso("pasa: después sólo dice ok y no problem", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "ok"),
     ("17:04", "NATAN", "no problem")), 0)
caso("niega: «robot is not in a»", chat(("17:05", "NATAN", "robot is not in a")), 3, "natan_no_lo_ha_escrito")
caso("niega: es una pregunta", chat(("17:05", "NATAN", "robot in a?")), 3, "natan_no_lo_ha_escrito")
caso("pasa: confirma y pregunta otra cosa", chat(("17:05", "NATAN", "yes, robot in a. what next?")), 0)
caso("pasa: con las coletillas del GO", chat(("17:05", "NATAN", "Yes, robot in A and not moving, hands off the gamepad")), 0)
caso("niega: «in a but rotated»", chat(("17:05", "NATAN", "robot in a but rotated a bit")), 3)
caso("niega: avisa en el mismo mensaje", chat(("17:05", "NATAN", "robot in a. battery is low")), 3, "natan_avisa_en_el_mismo_mensaje")
caso("niega: yo le pido moverlo después", chat(("17:00", "NATAN", "robot in a"),
     ("17:02", "CLAUDE", "Natan, please move it a bit to the left")), 3, "yo_le_pedi_moverlo_despues")
caso("niega: yo le pido llevarlo a la puerta después", chat(("17:00", "NATAN", "robot in a"),
     ("17:02", "CLAUDE", "Please drive the robot to the door and tell me.")), 3, "yo_le_pedi_moverlo_despues")
caso("niega: aviso mío de cruce después (el aviso falso de T63)", chat(("17:00", "NATAN", "robot in a"),
     ("17:02", "CLAUDE", "Natan: the model decided CROSS for T63. Now the robot WILL MOVE through the door.")), 3,
     "avise_de_un_cruce_despues")
for mia in ("Thanks Natan. Keep the robot in A and do not move it yet.",
            "Keep the robot in A, not moving, hands off the gamepad. The GO with the command comes next.",
            "Then just wait, nothing moves yet.",
            "T61 is finished. Please drive back to A, tell me \"robot in a\", and wait.",
            "Please drive the robot back to A with the gamepad.",
            "Today in T60 and T62 I told you not to drive back to A. That was wrong."):
    caso(f"pasa: frase mía inocua después («{mia[:38]}…»)", chat(("17:00", "NATAN", "robot in a"), ("17:02", "CLAUDE", mia)), 0)
caso("niega: mensaje real de tres líneas con «problem» (la ventana las junta con « / »)",
     chat(("17:05", "NATAN", "yeah the small turns migh be the problem idk. / robot in A / dunno like 3pm uk time?")), 3,
     "natan_avisa_en_el_mismo_mensaje")
caso("pasa: «ok / robot in a»", chat(("17:05", "NATAN", "ok / robot in a")), 0)
caso("niega: «robot in A, toilet break, back in 5»", chat(("17:05", "NATAN", "robot in A, toilet break, back in 5")), 3,
     "natan_avisa_en_el_mismo_mensaje")
caso("niega: cable de carga puesto", chat(("17:05", "NATAN", "robot in A, on but connected to the charging cable, so we will need to unplug before moving it")),
     3, "natan_avisa_en_el_mismo_mensaje")
caso("niega: después escribe «toilet»", chat(("17:05", "NATAN", "robot in a"), ("17:06", "NATAN", "toilet")), 3,
     "natan_escribe_otra_cosa_despues")
caso("pasa: frase mía real «put the robot away … write: robot in a»", chat(("17:00", "NATAN", "robot in a"),
     ("17:02", "CLAUDE", "Thanks. I will stop in time for you to put the robot away. When the robot is in A, write: robot in a.")), 0)
caso("pasa: después dice «at the stop» (él, en la seta)", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "at the stop")), 0)
caso("pasa: después dice «im at the stop»", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "im at the stop")), 0)
caso("niega: después dice «robot at the stop»", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "robot at the stop")), 3,
     "natan_escribe_otra_cosa_despues")
caso("niega: «robot in A, should i remove the tapes now?» (afirma y pregunta en la misma frase: se pide que lo confirme)",
     chat(("17:05", "NATAN", "robot in A, should i remove the tapes now?")), 3, "natan_no_lo_ha_escrito")
caso("niega: después dice «NO LISTO»", chat(("17:00", "NATAN", "robot in a"), ("17:03", "NATAN", "NO LISTO")), 3,
     "natan_escribe_otra_cosa_despues")
caso("pasa: «ok, robot in A, waiting»", chat(("17:05", "NATAN", "ok, robot in A, waiting")), 0)
caso("pasa: yo sólo digo que espero", chat(("17:00", "NATAN", "robot in a"),
     ("17:02", "CLAUDE", "Thanks. Pose A set. Waiting for the robot load to drop, then GO.")), 0)
T15 = chat(("16:40", "NATAN", "robot in a"), ("16:41", "CLAUDE", "thanks"))
caso("niega: sólo lo escribió antes de mi primera mirada de hoy", T15, 3, "solo_lo_escribio_antes_de_mi_primera_mirada_de_hoy",
     ahora="16:45", extra=["--desde-linea", "4"])
caso("pasa: lo escribe otra vez después de mi primera mirada", T15 + chat(("16:44", "NATAN", "robot in a")), 0,
     ahora="16:45", extra=["--desde-linea", "4"])
caso("niega: el chat tiene menos líneas que mi marca", T15, 3, "el_chat_tiene_menos_lineas_que_mi_marca", extra=["--desde-linea", "999"])
caso("falla cerrado: el chat no existe", None, 5)
caso("falla cerrado: chat vacío", "", 5)
caso("niega: la hora del mensaje va por delante del reloj", chat(("17:30", "NATAN", "robot in a")), 3,
     "la_hora_del_mensaje_va_por_delante_del_reloj")
caso("pasa: segundo ciclo (GO, parada, vuelta a A, lo escribe otra vez)",
     chat(("16:30", "NATAN", "robot in a"), ("16:32", "CLAUDE", GO % "T60"), ("16:50", "NATAN", "t60 robot still"),
          ("16:55", "CLAUDE", "Closed without crossing. Please drive the robot back to A with the gamepad and write \"robot in a\"."),
          ("17:08", "NATAN", "robot back in a")), 0)
caso("cuenta las líneas", chat(("17:00", "NATAN", "robot in a")), 0, extra=["--cuenta"], contiene=["LINEAS 2"])
caso("niega: mensaje de dos líneas con aviso en la segunda", "17:05  NATAN:  robot in a\nand the door is closed\n\n", 3,
     "natan_avisa_en_el_mismo_mensaje")
for frase in ("in a", "Robot is in A now", "robot back at A", "its in a", "yes robot still in a", "robot at point A", "ok, in A.",
              "robot in A", "yes, robot in A", "Robot in a, not moving", "the robot is back in A again"):
    caso(f"pasa: «{frase}»", chat(("17:05", "NATAN", frase)), 0)
for frase in ("in a minute", "going to a", "almost in a", "robot in b", "a", "robot near a", "will be in a soon", "not in a yet",
              "robot in a?", "is it in a", "moving it to a now"):
    caso(f"niega: «{frase}»", chat(("17:05", "NATAN", frase)), 3)
CIEGO = chat(("16:00", "NATAN", "robot in a"), ("16:02", "CLAUDE", GO % "T59"), ("16:20", "NATAN", "t59 robot still at 4.25 0.61"))
for modo in ([], ["--retro"], ["--natan"], ["--claude"], ["--retro", "--natan", "--claude"]):
    caso(f"ceguera: nada de la orden ni decimales con {modo or 'modo normal'}", CIEGO, 3, ahora="16:30", extra=modo,
         no_contiene=["1.11", "2.22", "3.33", "nav2", "sesion.sh", "4.25", "0.61"])
RETRO = (chat(("15:00", "NATAN", "robot in a"), ("15:02", "CLAUDE", GO % "T10"), ("15:20", "NATAN", "t10 robot still"),
              ("15:30", "CLAUDE", GO % "T11"), ("15:50", "NATAN", "robot in a"))
         + chat(("14:00", "CLAUDE", "Hi Natan, good afternoon."), ("14:05", "CLAUDE", GO % "T12"), ("14:30", "NATAN", "robot in a"),
                ("14:33", "CLAUDE", GO % "T13")))
caso("retro: dos días, 4 GO, pasan 2 y se niegan 2 (el «robot in a» de la víspera no vale)", RETRO, 3, ahora="14:40", extra=["--retro"],
     contiene=["RETRO_TOTAL gos=4 habria_pasado=2 habria_negado=2", "DIA (la hora retrocede en la línea",
               "T11 → NO_CONSTA motivo=hay_un_GO_mio_despues", "T12 → NO_CONSTA motivo=natan_no_lo_ha_escrito",
               "T10 → EN_A", "T13 → EN_A"])

bien = 0
for n, (nombre, texto, rc, motivo, ahora, extra, contiene, no_contiene) in enumerate(casos, 1):
    ruta = os.path.join(TMP, f"chat_{n:02d}.txt")
    if texto is not None:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto)
    r = subprocess.run([sys.executable, "-I", "-B", LECTOR, ruta, "--ahora", ahora] + extra, capture_output=True, text=True)
    salida = r.stdout + r.stderr
    fallos = []
    if r.returncode != rc:
        fallos.append(f"rc {r.returncode}, esperaba {rc}")
    if motivo and f"motivo={motivo}" not in salida:
        fallos.append(f"falta motivo={motivo}")
    fallos += [f"falta «{c}»" for c in contiene if c not in salida]
    fallos += [f"SOBRA «{c}»" for c in no_contiene if c in salida]
    bien += not fallos
    if fallos:
        print(f"MAL  {n:02d} {nombre}: {'; '.join(fallos)}\n     última línea: {salida.strip().splitlines()[-1] if salida.strip() else '(nada)'}")
    elif "-v" in sys.argv:
        print(f"bien {n:02d} {nombre}")
shutil.rmtree(TMP, ignore_errors=True)
print(f"chat_eventos.py: {bien} de {len(casos)} casos bien")
sys.exit(0 if bien == len(casos) else 1)
