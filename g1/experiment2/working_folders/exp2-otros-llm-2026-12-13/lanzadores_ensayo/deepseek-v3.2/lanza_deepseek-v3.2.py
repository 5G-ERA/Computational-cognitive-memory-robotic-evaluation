#!/usr/bin/env python3
"""Lanzador de C2 y C3 con DeepSeek V3.2 (deepseek.v3.2) en Amazon Bedrock por el punto bedrock-mantle · alias deepseek-v3.2.

GENERADO por guiones/prepara_modelo.py: NO SE EDITA A MANO. Lleva FIJADOS (ANCLA) los sha256 de las ocho configuraciones
del alias (una por variante), de los guiones que toman parte en una llamada y del código de llm, escalera, arnés y
con_bedrock.sh con el que se preparó y se ensayó. Si cualquiera de ellos cambia, este lanzador se niega (sale 3) hasta
que se prepare otra vez y se repita el ensayo en seco. Toda la lógica está en guiones/corre_mantle.py:

  lanza_deepseek-v3.2.py sonda  COND CONFIG SHA AUTORIZACION SALIDA                 (1 llamada)
  lanza_deepseek-v3.2.py llama  COND PREP SALIDA CONFIG SHA AUTORIZACION            (5 llamadas · E0)
  lanza_deepseek-v3.2.py repite COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E0 otra vez)
  lanza_deepseek-v3.2.py tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION   (5 llamadas · E1 o su repetición)
Cada orden que llama necesita el sí de Adrián EN EL MOMENTO, en su AUTORIZACION_*.txt.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ANCLA = {
    "alias": "deepseek-v3.2",
    "modelo": "deepseek.v3.2",
    "nombre": "DeepSeek V3.2",
    "url": "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions",
    "limite_tokens": 65536,
    "configs": {
        "pleno": [
            "config_mantle_deepseek-v3.2.json",
            "59104c1c2873940e7d1b65c996c6677312d332fa6daf6e53cea8784ff2b86e9c"
        ],
        "sin_reasoning_effort": [
            "config_mantle_deepseek-v3.2.sin_reasoning_effort.json",
            "e0c568d4f6b8b5b3b856c470e37457cf25d107101e3f622b103e5ef504e813ec"
        ],
        "sin_temperature": [
            "config_mantle_deepseek-v3.2.sin_temperature.json",
            "b4deb5ed074e7e50c08e0cdf69dcbc32671dbf4a7a10426bd30a11754e7f025e"
        ],
        "sin_top_p": [
            "config_mantle_deepseek-v3.2.sin_top_p.json",
            "63f5c746ed84a4e5201466177bb6fcc7342f7c0e9e483eb6b254fea9507a5912"
        ],
        "sin_reasoning_effort_temperature": [
            "config_mantle_deepseek-v3.2.sin_reasoning_effort_temperature.json",
            "601687f770e5ca2e9b659c5aa19bf99941907d3db71ff666fa6c87777b0388ce"
        ],
        "sin_reasoning_effort_top_p": [
            "config_mantle_deepseek-v3.2.sin_reasoning_effort_top_p.json",
            "66ef6aa0883424973fa022e51b935522b0a699aba5f3a010b82d3cc5db8ab203"
        ],
        "sin_temperature_top_p": [
            "config_mantle_deepseek-v3.2.sin_temperature_top_p.json",
            "eb58892e4afbd6520dc44d915fb8a6917169fe1c45d1839032aa63a267021657"
        ],
        "minimo": [
            "config_mantle_deepseek-v3.2.minimo.json",
            "349c3558cbdc86df5848e3e3e56533e7d6a7d6ae3d7b0f074d472f1a25289992"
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
