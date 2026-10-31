import functools
import json
import os
import pathlib

import pytest

from pipeline.qa.measure import reach, sensitivity

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
ALLOW_LIST = ROOT / "registry" / "measurement" / "dead_keys.json"
ALL = sorted(p.stem for p in (ROOT / "registry" / "characters").glob("*.json"))
TEMPLATE = "characters/{character}.json"


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _own(name):
    return f"characters/{name}.json"


@functools.lru_cache(maxsize=None)
def _anatomy(name):
    return tuple(rel for rel in reach.reached_files(_cfg(name), name, REG) if rel.startswith("anatomy/"))


def _template(key, name):
    return key.replace(_own(name) + ":", TEMPLATE + ":", 1)


@functools.lru_cache(maxsize=None)
def _scan():
    jobs = [(name, key) for name in ALL for rel in (_own(name), *_anatomy(name))
            for key in sensitivity.key_paths(REG, rel)]
    # a key no valid step can perturb, or one live only at a larger step (quantised), is not dead
    results = sensitivity.perturb_all(jobs, REG, os.cpu_count(), metrics=False)
    dead = {name: set() for name in ALL}
    archetype_live = set()
    for r in results:
        if r["key"].startswith("anatomy/"):
            if r["status"] == "dead":
                dead[r["name"]].add(r["key"])
            else:
                archetype_live.add(r["key"])
        elif r["status"] == "dead":
            dead[r["name"]].add(_template(r["key"], r["name"]))
    # a shared key is dead only when no character it reaches reads it
    return {name: keys - archetype_live for name, keys in dead.items()}


def _allowed():
    return json.loads(ALLOW_LIST.read_text(encoding="utf-8"))


def _has(name, entry_key):
    rel, _, pointer = entry_key.partition(":")
    if rel == TEMPLATE:
        rel = _own(name)
    elif rel.startswith("characters/") and rel != _own(name):
        return False
    elif rel.startswith("anatomy/") and rel not in _anatomy(name):
        return False
    return f"{rel}:{pointer}" in sensitivity.key_paths(REG, rel)


@pytest.mark.parametrize("character", ALL)
def test_no_unlisted_dead_key(character):
    allowed = {_template(e["key"], character) for e in _allowed()}
    unlisted = sorted(_scan()[character] - allowed)
    assert not unlisted, (
        f"{character}: perturbing these keys leaves every build output unchanged, so no code reads "
        f"them; wire them up, delete them, or allow-list each in {ALLOW_LIST.name} with a reason: {unlisted}")


def test_every_allow_listed_dead_key_is_still_dead():
    stale = []
    for entry in _allowed():
        having = [n for n in ALL if _has(n, entry["key"])]
        if not having or any(_template(entry["key"], n) not in _scan()[n] for n in having):
            stale.append(entry["key"])
    assert not stale, f"allow-listed keys that some code now reads, or that no character has: {stale}"


def test_every_allow_list_entry_has_a_reason():
    entries = _allowed()
    assert all(isinstance(e.get("reason"), str) and e["reason"].strip() for e in entries)
    keys = [e["key"] for e in entries]
    assert len(keys) == len(set(keys))
