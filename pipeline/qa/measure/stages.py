from __future__ import annotations
import json
import os

from pipeline.draw.schema import validate_against
from pipeline.qa.measure import TOOL_VERSION
from pipeline.qa.measure.reach import registry_hash
from pipeline.qa.measure.schema import load_schema
from pipeline.qa.measure.vocabulary import vocabulary_for

STAGES = ("declare", "annotate", "align", "reconstruct", "measure", "sensitivity", "fit", "report")


def _check_stage(stage: str) -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage!r}; valid stages are {list(STAGES)}")


def header(stage: str, cfg: dict, name: str, registry_dir: str,
           reference_hashes: dict, plugins: dict) -> dict:
    _check_stage(stage)
    return {
        "tool": TOOL_VERSION,
        "vocabulary": vocabulary_for(cfg, registry_dir).version,
        "plugins": dict(plugins),
        "registry_hash": registry_hash(cfg, name, registry_dir),
        "reference_hashes": dict(reference_hashes),
    }


def _path(stage: str, name: str, out_root: str) -> str:
    return os.path.join(out_root, name, f"{stage}.json")


def validate_result(stage: str, doc: dict, label: str, registry_dir: str = "registry") -> None:
    _check_stage(stage)
    schema = load_schema("measure_result", registry_dir)
    stage_schema = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{stage}"}
    validate_against(stage_schema, "measure_result", doc, label)


def write_result(stage: str, name: str, doc: dict, out_root: str = "renders/measure",
                 registry_dir: str = "registry") -> str:
    path = _path(stage, name, out_root)
    validate_result(stage, doc, path, registry_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
    return path


def read_result(stage: str, name: str, out_root: str, expected_header: dict) -> dict | None:
    _check_stage(stage)
    path = _path(stage, name, out_root)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return doc if doc.get("header") == expected_header else None
