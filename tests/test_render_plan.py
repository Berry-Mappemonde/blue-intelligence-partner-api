import re
from pathlib import Path

RENDER_YAML = Path(__file__).parent.parent / "render.yaml"


def test_render_yaml_never_asks_for_the_sleeping_free_plan() -> None:
    plans = re.findall(r"^\s*plan:\s*[\"']?([\w.-]+)", RENDER_YAML.read_text(), re.MULTILINE)
    assert plans
    assert "free" not in plans
