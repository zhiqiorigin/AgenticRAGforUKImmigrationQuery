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


def test_agent_v2_has_no_llm_tool_planning_node():
    assert not Path("app/core/agent_v2/graph/nodes/tool_planning.py").exists()
    builder = Path("app/core/agent_v2/graph/builder.py").read_text(encoding="utf-8")
    assert "ToolPlanningNode" not in builder
    assert "ToolDispatchNode" in builder


def test_answer_and_reflection_agents_do_not_import_retrieval_tools():
    nodes = Path("app/core/agent_v2/graph/nodes")
    violations = []
    for filename in ["evidence_answer.py", "critic.py"]:
        source = (nodes / filename).read_text(encoding="utf-8")
        if "agent_v2.tools.retrieval" in source or "AgentV2SearchTools" in source:
            violations.append(filename)
    assert violations == []


def test_new_agent_core_does_not_import_legacy_graph_nodes():
    violations = []
    for path in Path("app/core/agent_core").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "agent_v2.graph" in source or "graph.nodes" in source:
            violations.append(str(path))
    assert violations == []


def test_capability_owned_runtime_directories_exist():
    assert Path("app/core/agent_core").is_dir()
    assert Path("app/core/model_providers").is_dir()
    assert Path("app/core/retrieval/methods").is_dir()


def test_retrieval_methods_do_not_import_agent_runtime():
    violations = []
    for path in Path("app/core/retrieval/methods").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "app.core.agent_core" in source or "app.core.agent_v2" in source:
            violations.append(str(path))
    assert violations == []
