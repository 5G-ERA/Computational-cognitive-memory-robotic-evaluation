#!/usr/bin/env python3
"""Lanzador de C2 y C3 con Qwen3 235B A22B (2507) (qwen.qwen3-235b-a22b-2507) en Amazon Bedrock por el punto bedrock-mantle · alias qwen3-235b.

GENERADO por guiones/prepara_modelo.py: NO SE EDITA A MANO. Lleva FIJADOS (ANCLA) los sha256 de las ocho configuraciones
del alias (una por variante), de los guiones que toman parte en una llamada y del código de llm, escalera, arnés y
con_bedrock.sh con el que se preparó y se ensayó. Si cualquiera de ellos cambia, este lanzador se niega (sale 3) hasta
que se prepare otra vez y se repita el ensayo en seco. Toda la lógica está en guiones/corre_mantle.py:

  lanza_qwen3-235b.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                 (1 llamada)
  lanza_qwen3-235b.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION            (5 llamadas · E0)
  lanza_qwen3-235b.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E0 otra vez)
  lanza_qwen3-235b.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E1 o su repetición)
Cada orden que llama necesita el sí de Adrián EN EL MOMENTO, en su AUTORIZACION_*.txt.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANCLA = {
    "alias": "qwen3-235b",
    "modelo": "qwen.qwen3-235b-a22b-2507",
    "nombre": "Qwen3 235B A22B (2507)",
    "url": "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions",
    "limite_tokens": 65536,
    "configs": {
        "pleno": [
            "config_mantle_qwen3-235b.json",
            "36f67c332593487102f5712c2a1cb929c8a546dfeefc43f2705f9ca600f7fa4e"
        ],
        "sin_reasoning_effort": [
            "config_mantle_qwen3-235b.sin_reasoning_effort.json",
            "5d6beecdc4c2d360fa3b9765a1d846ca3fc70d8fe73f11b2f1200888251d6a5a"
        ],
        "sin_temperature": [
            "config_mantle_qwen3-235b.sin_temperature.json",
            "1d03087d856126967f99623b3f3e0aeb85cc89f85c6f19c0f14b3ebaa4e7fb4d"
        ],
        "sin_top_p": [
            "config_mantle_qwen3-235b.sin_top_p.json",
            "296d1c28e6b6a167a7d48fdd2e0eaf04173d0dec172df229f02d188e9c3c7433"
        ],
        "sin_reasoning_effort_temperature": [
            "config_mantle_qwen3-235b.sin_reasoning_effort_temperature.json",
            "b7b990b1fdf49b553e92023066a1cf9a41a667cb2856ba27356c0b96ea4be2a3"
        ],
        "sin_reasoning_effort_top_p": [
            "config_mantle_qwen3-235b.sin_reasoning_effort_top_p.json",
            "5afdf382cda9a8bd7d40f82e11e230e14c32dcabd1296087e169dfb6072bcf71"
        ],
        "sin_temperature_top_p": [
            "config_mantle_qwen3-235b.sin_temperature_top_p.json",
            "caaf168eec58ce20585fb4586afec2f84e38eee852c9a47de2c741acb9a77e4b"
        ],
        "minimo": [
            "config_mantle_qwen3-235b.minimo.json",
            "2887496ee79e1932aed289b8b4edef156149636a7e7a1d236a9c86fb04d8b012"
        ]
    },
    "guiones": {
        "mantle_comun.py": "6db8382de128857fd95f8654095e33094a6c814268c696277615bd477180bce9",
        "corre_mantle.py": "98c96c5313663f4ca62bf9e6e09d3112083b306421e657ca30a21c200a1ca6ff",
        "comprueba_autorizacion.py": "56753d6e48f1e487a112ecc95cfe5f256d161d33547d3a068c402a2fead1d7ab",
        "compara_precio.py": "60374f88febc50a3758161f4d69ef066942907f690afc629154179a1168ddac6",
        "presupuesto_mantle.py": "665cf866c5391fdcc56c3bfcfd72453bf60297ba4cda87a05e5fcdd8aad60a13",
        "sonda_mantle.py": "142e7c2101a400b86acf20717f9b885efe060a8a05f1c343beee00e974c7df1d"
    },
    "codigo": {
        "corre_llm.py": "98bed5d6a5a45e443c3246071fd06e006edc5fb64cdb9474f24dbb64848765d9",
        "llm_comun.py": "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6",
        "escalera.py": "10d0eefc5d019a943814744190a44156027040ff57e57eac133931c9912e7d56",
        "arnes_api.py": "6dcd1efa16d9c8d9ed3b9e8a3b67247eff23ad8e925749020e6d4ab2bdefde2e",
        "con_bedrock.sh": "a22636c7ce10c5c95c26187ae57ecb3a49ed1ab7f90b15777f5edaaf3626f09a"
    }
}
sys.path.insert(0, str(AQUI.parent / "guiones"))
import corre_mantle  # noqa: E402

if __name__ == "__main__":
    corre_mantle.main(ANCLA, AQUI)
