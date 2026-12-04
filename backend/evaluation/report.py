import csv
from pathlib import Path

from evaluation.dataset import RESTRAINT_IDS

METRICS = [
    "expected_behavior",
    "consistent_with_reference",
    "cites_source",
    "card_rendered",
    "retrieved_expected_url",
    "grounded",
]


# 1
def flatten(row: dict) -> dict:
    example, run = row["example"], row["run"]
    outputs = run.outputs or {}
    flat = {
        "id": example.metadata["id"],
        "categoria": example.metadata["categoria"],
        "contencion": example.metadata["id"] in RESTRAINT_IDS,
        "pregunta": example.inputs["pregunta"],
        "respuesta": outputs.get("answer", f"ERROR: {run.error}"),
        "busquedas": " | ".join(outputs.get("searches", [])),
    }
    for result in row["evaluation_results"]["results"]:
        flat[result.key] = result.score
        flat[f"razon_{result.key}"] = result.comment or ""
    # 2
    flat["revision_humana"] = ""
    return flat


# 3
def tally(rows: list[dict], metric: str) -> str:
    scores = [row.get(metric) for row in rows if row.get(metric) is not None]
    return f"{sum(bool(score) for score in scores)} de {len(scores)}"


def summarize(rows: list[dict]) -> str:
    lines = [f"{metric:<28}{tally(rows, metric)}" for metric in METRICS]
    lines.append("")
    lines.append("expected_behavior por categoría:")
    for category in dict.fromkeys(row["categoria"] for row in rows):
        group = [row for row in rows if row["categoria"] == category]
        lines.append(f"  {category:<26}{tally(group, 'expected_behavior')}")
    restraint = [row for row in rows if row["id"] in RESTRAINT_IDS]
    lines.append("")
    lines.append(
        f"{'Contención (9, 17, 18, 19)':<28}{tally(restraint, 'expected_behavior')}"
    )
    return "\n".join(lines)


def write_csv(rows: list[dict], path: Path) -> None:
    columns = list(dict.fromkeys(key for row in rows for key in row))
    path.parent.mkdir(exist_ok=True)
    # utf-8-sig lets Excel and Numbers read the accents.
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
