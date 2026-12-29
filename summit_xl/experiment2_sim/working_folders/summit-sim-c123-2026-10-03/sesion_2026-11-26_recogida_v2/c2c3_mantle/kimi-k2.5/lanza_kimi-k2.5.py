#!/usr/bin/env python3
"""Lanzador de C2 y C3 con Kimi K2.5 (Moonshot AI) (moonshotai.kimi-k2.5) en Amazon Bedrock por el punto bedrock-mantle · alias kimi-k2.5.

GENERADO por guiones/prepara_modelo.py: NO SE EDITA A MANO. Lleva FIJADOS (ANCLA) los sha256 de las ocho configuraciones
del alias (una por variante), de los guiones que toman parte en una llamada y del código de llm, escalera, arnés y
con_bedrock.sh con el que se preparó y se ensayó. Si cualquiera de ellos cambia, este lanzador se niega (sale 3) hasta
que se prepare otra vez y se repita el ensayo en seco. Toda la lógica está en guiones/corre_mantle.py:

  lanza_kimi-k2.5.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                 (1 llamada)
  lanza_kimi-k2.5.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION            (5 llamadas · E0)
  lanza_kimi-k2.5.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E0 otra vez)
  lanza_kimi-k2.5.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E1 o su repetición)
Cada orden que llama necesita el sí de Adrián EN EL MOMENTO, en su AUTORIZACION_*.txt.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANCLA = {
    "alias": "kimi-k2.5",
    "modelo": "moonshotai.kimi-k2.5",
    "nombre": "Kimi K2.5 (Moonshot AI)",
    "url": "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions",
    "limite_tokens": 65536,
    "configs": {
        "pleno": [
            "config_mantle_kimi-k2.5.json",
            "a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27"
        ],
        "sin_reasoning_effort": [
            "config_mantle_kimi-k2.5.sin_reasoning_effort.json",
            "76ec8a9b559661bbfbc0c4a9aeca114409700e39fed639bb15318bae2618dad4"
        ],
        "sin_temperature": [
            "config_mantle_kimi-k2.5.sin_temperature.json",
            "ba52d9e8113376f8f71d73e1b3fee973831b590aafe7284a7ce8b376351db020"
        ],
        "sin_top_p": [
            "config_mantle_kimi-k2.5.sin_top_p.json",
            "6dc2f76a955b6b6aa69911d4eaae9582c6528f2c38717424e4d69027dcc63ba0"
        ],
        "sin_reasoning_effort_temperature": [
            "config_mantle_kimi-k2.5.sin_reasoning_effort_temperature.json",
            "047cb2fd38cd2b535bb49d383619328a39478c9cc845c7306fa789b3765cb639"
        ],
        "sin_reasoning_effort_top_p": [
            "config_mantle_kimi-k2.5.sin_reasoning_effort_top_p.json",
            "8881831632e148d7ac168e14e92afeb83e512ed45cd089b5e121ab2528230497"
        ],
        "sin_temperature_top_p": [
            "config_mantle_kimi-k2.5.sin_temperature_top_p.json",
            "d2e257789b4ea6cf424edf5ae8a26ce44cebc2f8a0b22944d371bd4023acbc60"
        ],
        "minimo": [
            "config_mantle_kimi-k2.5.minimo.json",
            "53fdff6b7bda12b706527d59385d11032d8f006624668398a06b17eb24e24c79"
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
