from pathlib import Path


def test_agent_v2_does_not_import_legacy_agent_package():
    assert not Path("app/core/agent").exists()
    agent_v2_root = Path("app/core/agent_v2")
    violations = []
    for path in agent_v2_root.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "app.core.agent." in source:
            violations.append(str(path))

    assert violations == []


def test_runtime_does_not_import_legacy_agent_package():
    violations = []
    for path in Path("app").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "app.core.agent." in source:
            violations.append(str(path))

    assert violations == []
