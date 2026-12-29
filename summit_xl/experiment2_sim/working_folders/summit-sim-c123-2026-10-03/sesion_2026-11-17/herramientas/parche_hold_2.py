from pathlib import Path
f = Path.home() / "Documents/g1_pila_parada/src/g1_goto.py"
t = f.read_text()
a = '''                                        lg.write(f"DOOR-ENG frozen t={now-t0:.0f}s yaw={yaw:+.1f} he={he:+.1f} he_map={he_map:+.1f} "
                                                 f"quieto={now-eng[hq]:.1f}s v={_hv:.3f} yr={_hw:.1f} espera={now-eng[h0]:.1f}s\\n")
'''
b = '''                                        _hqs = now - eng["hq"]; _hes = now - eng["h0"]
                                        lg.write(f"DOOR-ENG frozen t={now-t0:.0f}s yaw={yaw:+.1f} he={he:+.1f} he_map={he_map:+.1f} "
                                                 f"quieto={_hqs:.1f}s v={_hv:.3f} yr={_hw:.1f} espera={_hes:.1f}s\\n")
'''
assert t.count(a) == 1, t.count(a)
t = t.replace(a, b)
f.write_text(t)
print("parche 2 aplicado")
