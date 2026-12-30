"""Verifica della forma e di una sola invariante fra campi."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator
root = Path(__file__).parent
schema = json.loads((root / "sposta.schema.json").read_text())
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
for name, payload in json.loads((root / "esempi.json").read_text()).items():
    outcome = "forma non valida"
    if validator.is_valid(payload):
        a, b = payload["origin"], payload["destination"]
        outcome = ("revisioni incompatibili" if a["worldId"] == b["worldId"]
                   and a["revision"] != b["revision"] else "forma ammessa")
    expected = {"valido": "forma ammessa",
                "stesso_mondo_revisioni_diverse": "revisioni incompatibili"}
    if outcome != expected.get(name, "forma non valida"):
        raise ValueError(name)
    print(name, outcome)
