import json
import shutil
from pathlib import Path

from scripts.snapshot_guard import DATA, check, name_problem


def test_committed_snapshot_is_clean() -> None:
    assert check(DATA, DATA, 0.02) == []


def test_rejects_world_run_false_positives() -> None:
    assert name_problem("Customs Law](https://hukoomi.gov.qa/customs-law.jpg?x=1)")
    assert name_problem("Hamad International Airport")
    assert name_problem("ricultural")
    assert name_problem("")
    assert name_problem("Doha Port") is None
    assert name_problem("深圳机场码头口岸 (Shenzhen Airport Ferry Terminal)") is None
    assert name_problem("Road Town Jetty / Port of Road Town") is None


def polluted_copy(tmp: Path) -> Path:
    for name in ("ports_of_entry.geojson", "zones.json", "marinas.geojson"):
        shutil.copy(DATA / name, tmp / name)
    ports = json.loads((tmp / "ports_of_entry.geojson").read_text())
    sample = dict(ports["features"][0])
    sample["properties"] = {**sample["properties"], "name": "Hamad International Airport"}
    heuristic = dict(ports["features"][1])
    heuristic["properties"] = {**heuristic["properties"], "geocode_source": "sample"}
    ports["features"] = [sample, heuristic] + ports["features"][2:]
    (tmp / "ports_of_entry.geojson").write_text(json.dumps(ports))
    return tmp


def test_rejects_polluted_snapshot(tmp_path: Path) -> None:
    problems = check(polluted_copy(tmp_path), DATA, 0.02)
    assert any("airport" in problem for problem in problems)
    assert any("degraded value" in problem for problem in problems)


def test_rejects_a_large_drop(tmp_path: Path) -> None:
    data = polluted_copy(tmp_path)
    ports = json.loads((data / "ports_of_entry.geojson").read_text())
    ports["features"] = ports["features"][2:1000]
    (data / "ports_of_entry.geojson").write_text(json.dumps(ports))
    assert any("down from" in problem for problem in check(data, DATA, 0.02))
