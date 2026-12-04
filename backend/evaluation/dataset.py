import json
from pathlib import Path

DATASET_NAME = "banamex-preguntas-prueba"
DATA_FILE = Path(__file__).parent / "data" / "preguntas_prueba.json"

# The questions where the right behaviour is to hold back.
RESTRAINT_IDS = {9, 17, 18, 19}


def examples() -> list[dict]:
    rows = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return [
        {
            # 1
            "inputs": {"pregunta": row["pregunta"]},
            # 2
            "outputs": {
                "comportamiento_esperado": row["comportamiento_esperado"],
                "respuesta_referencia": row["respuesta_referencia"],
            },
            # 3
            "metadata": {"id": row["id"], "categoria": row["categoria"]},
        }
        for row in rows
    ]
