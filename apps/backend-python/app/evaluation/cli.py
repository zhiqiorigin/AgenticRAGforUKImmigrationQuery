from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import importlib
import sys
from collections.abc import Callable, Iterator, Sequence

from app.evaluation.catalog import render_catalog


@dataclass(frozen=True)
class CommandSpec:
    group: str
    action: str
    target: str
    description: str
    tier: str
    fixed_args: tuple[str, ...] = ()
    forbidden_options: tuple[str, ...] = ()


COMMANDS = (
    CommandSpec("thesis", "run", "app.evaluation.core.commands:run_full_chapter5_main", "run the formal Chapter 5 pipeline", "formal"),
    CommandSpec("thesis", "validate", "app.evaluation.core.commands:validate_datasets_main", "validate one Chapter 5 dataset", "supporting"),
    CommandSpec("thesis", "systems", "app.evaluation.core.commands:run_systems_main", "generate and freeze system outputs", "supporting"),
    CommandSpec("thesis", "score", "app.evaluation.core.commands:score_outputs_main", "score frozen outputs", "supporting"),
    CommandSpec("thesis", "retrieval", "app.evaluation.core.commands:run_retrieval_main", "run Table 5.2 retrieval evaluation", "supporting"),
    CommandSpec("thesis", "ragas", "app.evaluation.core.commands:run_ragas_main", "run Table 5.3b RAGAS evaluation", "supporting"),
    CommandSpec("thesis", "judges", "app.evaluation.core.commands:run_judges_main", "run optional LLM judges", "diagnostic"),
    CommandSpec("thesis", "report", "app.evaluation.core.commands:build_report_main", "rebuild Chapter 5 report from saved artifacts", "supporting"),
    CommandSpec("thesis", "agentic", "app.evaluation.core.commands:run_agentic_chapter5_main", "run Chapter 5 systems for Agentic RAG only", "supporting"),
    CommandSpec(
        "agents",
        "run",
        "app.evaluation.run_agent_workflow_eval:main",
        "run formal D1 and D2 isolated Agent evaluation",
        "formal",
        fixed_args=("--dataset", "all"),
        forbidden_options=("--dataset",),
    ),
    CommandSpec("agents", "validate", "app.evaluation.validate_agent_workflow_datasets:main", "validate D1/D2/D3 datasets", "supporting"),
    CommandSpec(
        "agents",
        "run-agent1",
        "app.evaluation.run_agent_workflow_eval:main",
        "run D1 alone for scoped recovery or debugging",
        "supporting",
        fixed_args=("--dataset", "agent1"),
        forbidden_options=("--dataset",),
    ),
    CommandSpec(
        "agents",
        "run-reflection",
        "app.evaluation.run_agent_workflow_eval:main",
        "run D2 alone for scoped recovery or debugging",
        "supporting",
        fixed_args=("--dataset", "reflection"),
        forbidden_options=("--dataset",),
    ),
    CommandSpec("agents", "combine", "app.evaluation.combine_agent_workflow_runs:main", "combine saved Agent runs without model calls", "supporting"),
    CommandSpec("agents", "render", "app.evaluation.render_agent_workflow_report:main", "rebuild Agent HTML/CSV reports", "supporting"),
    CommandSpec("agents", "build-datasets", "app.evaluation.build_agent_workflow_datasets:main", "rebuild versioned Agent datasets", "supporting"),
    CommandSpec(
        "diagnostics",
        "workflow",
        "app.evaluation.run_agent_workflow_eval:main",
        "run optional D3 integrated workflow diagnostics",
        "diagnostic",
        fixed_args=("--dataset", "workflow"),
        forbidden_options=("--dataset",),
    ),
)


def main(argv: Sequence[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help", "help"}:
        print(render_help())
        return
    if args[0] == "list":
        print(render_catalog())
        return
    if len(args) < 2:
        raise SystemExit(f"Expected GROUP ACTION.\n\n{render_help()}")
    spec = find_command(args[0], args[1])
    forwarded = args[2:]
    reject_forbidden_options(spec, forwarded)
    handler = load_handler(spec.target)
    with forwarded_argv([*spec.fixed_args, *forwarded]):
        handler()


def find_command(group: str, action: str) -> CommandSpec:
    match = next(
        (item for item in COMMANDS if item.group == group and item.action == action),
        None,
    )
    if match is None:
        raise SystemExit(f"Unknown evaluation command: {group} {action}\n\n{render_help()}")
    return match


def reject_forbidden_options(spec: CommandSpec, args: Sequence[str]) -> None:
    for option in spec.forbidden_options:
        if option in args or any(arg.startswith(f"{option}=") for arg in args):
            raise SystemExit(
                f"{spec.group} {spec.action} fixes {option}. "
                "Use the dedicated diagnostics command for a different experiment tier."
            )


def load_handler(target: str) -> Callable[[], None]:
    module_name, function_name = target.split(":", maxsplit=1)
    module = importlib.import_module(module_name)
    return getattr(module, function_name)


@contextmanager
def forwarded_argv(args: Sequence[str]) -> Iterator[None]:
    previous = sys.argv
    sys.argv = ["python -m app.evaluation", *args]
    try:
        yield
    finally:
        sys.argv = previous


def render_help() -> str:
    lines = [
        "UKVisaCompass evaluation CLI",
        "",
        "Primary commands:",
        "  python -m app.evaluation thesis run [options]",
        "  python -m app.evaluation agents run [options]",
        "",
        "Dataset catalog:",
        "  python -m app.evaluation list",
        "",
        "Available commands:",
    ]
    for tier in ("formal", "supporting", "diagnostic"):
        lines.append(f"  {tier}:")
        for item in COMMANDS:
            if item.tier == tier:
                lines.append(f"    {item.group:<12} {item.action:<16} {item.description}")
    lines.extend(
        [
            "",
            "Pass --help after a command to see its existing options, for example:",
            "  python -m app.evaluation agents run --help",
        ]
    )
    return "\n".join(lines)
