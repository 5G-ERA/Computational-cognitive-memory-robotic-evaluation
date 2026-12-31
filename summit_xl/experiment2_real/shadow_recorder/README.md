# The shadow recorder of the physical Summit XL

The shadow ran beside the robot's traversal in November 2026 and froze the
record at the aligned pre-entry point. It recorded the eleven frozen stops of
10, 17 and 23 November in
[`experiment2_current/`](../../../experiment2_current/), which Supplementary
Note 4.7 reads. It sends no commands to the robot: a separate listener counted
the commands during each run.

| File | What it is |
|---|---|
| `M3_lazo/lazo_sombra_ros.py` | The shadow loop on the robot's host: waits for the alignment mark, freezes the cut and writes the chained record |
| `M3_lazo/corre_sombra_robot.py` | Runs one shadow episode per order |
| `F5b_exploracion/ejecutor_exploracion.py` | The executor the shadow loop uses: stops at each frontier |
| `F34_summit_real_C3/sombra_robot.sh` | Starts a shadow session from the lab workstation |
| `F34_summit_real_C3/sombra_en_robot.sh` | The robot side, called by `sombra_robot.sh` over ssh |
| `F34_summit_real_C3/cuenta_ordenes_sombra.py` | The separate listener that counts commands during a run |
| `F34_summit_real_C3/sube_codigo_robot.sh` | Uploads to the robot only the code and files the shadow reads |

The records of all eleven frozen stops name the SHA-256 of
`lazo_sombra_ros.py` (`758047cb…`), `corre_sombra_robot.py` (`1ac06495…`) and
`ejecutor_exploracion.py` (`ec49b138…`), the files copied here.
`lazo_sombra_ros.py`, `sombra_robot.sh` and `sombra_en_robot.sh` also have the
hashes recorded in the robot kit's lists of 17 December. The file headers are
those of 4 November, written before the first run on the robot.

**This copy does not run from here.** It imports modules of the November loop
that are not in this repository (`lazo_llm_ros`, `corre_lazo_llm` and the F5
harness it loads). The list of files that `sube_codigo_robot.sh` uploads
(`LISTA_CODIGO_ROBOT.txt`) is not included. Paths are those of the machines it
ran on. Comments are in Spanish.

Each file is a byte-for-byte copy of the file in the working folder on
31 December 2026; [`../MANIFEST.json`](../MANIFEST.json) gives its SHA-256 and
its source.
