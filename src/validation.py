import json
from pathlib import Path

from jsonschema import Draft202012Validator


SCHEMA_FILES = {
    "paper": "paper.schema.json",
    "input": "claim_input.schema.json",
    "prediction": "prediction.schema.json",
    "annotation": "student_annotation.schema.json",
    "review": "review.schema.json",
}


def schema_for(kind, schema_dir=Path("schemas")):
    path = Path(schema_dir) / SCHEMA_FILES[kind]
    return json.loads(path.read_text(encoding="utf-8"))


def validate_schema(record, kind, schema_dir=Path("schemas")):
    validator = Draft202012Validator(schema_for(kind, schema_dir))
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(f"{'/'.join(map(str, error.path))}: {error.message}" for error in errors)
        raise ValueError(f"{kind} schema validation failed: {details}")


def validate_prediction(prediction, paper, expected_instance_id=None, schema_dir=Path("schemas")):
    validate_schema(prediction, "prediction", schema_dir)
    if expected_instance_id is not None and prediction["instance_id"] != expected_instance_id:
        raise ValueError(f"Wrong instance_id: expected {expected_instance_id}, got {prediction['instance_id']}")
    bids = {block["bid"] for block in paper["blocks"]}
    missing = sorted(set(prediction["predicted_eids"]) - bids)
    if missing:
        raise ValueError(f"Unknown evidence bid(s): {', '.join(missing)}")
