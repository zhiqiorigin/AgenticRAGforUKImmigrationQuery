import pytest

from app.evaluation.evaluate_thesis_answers import validate_judge_repeats
from app.evaluation.run_artifacts import prepare_run_directory, reset_run_targets


def test_existing_run_is_replaced_automatically(tmp_path):
    existing = tmp_path / "reports" / "run_1"
    existing.mkdir(parents=True)
    (existing / "stale.json").write_text("stale", encoding="utf-8")

    reset_run_targets([existing])

    assert not existing.exists()


def test_prepare_removes_complete_run_before_recreating_it(tmp_path):
    target = tmp_path / "reports" / "run_1"
    target.mkdir(parents=True)
    (target / "stale.json").write_text("stale", encoding="utf-8")

    prepare_run_directory(target)

    assert target.is_dir()
    assert list(target.iterdir()) == []


def test_reset_validates_all_targets_before_deleting_any(tmp_path):
    run_dir = tmp_path / "scored" / "run_1"
    invalid_target = tmp_path / "reports" / "run_1"
    run_dir.mkdir(parents=True)
    (run_dir / "keep.json").write_text("keep", encoding="utf-8")
    invalid_target.parent.mkdir(parents=True)
    invalid_target.write_text("not a directory", encoding="utf-8")

    with pytest.raises(ValueError, match="must be directories"):
        reset_run_targets([run_dir, invalid_target])

    assert (run_dir / "keep.json").exists()


@pytest.mark.parametrize("judge_repeats", [1, 2, 3])
def test_evaluation_allows_any_positive_judge_repeat_count(judge_repeats):
    validate_judge_repeats(
        judge_repeats=judge_repeats,
        skip_judge=False,
    )


def test_evaluation_rejects_zero_judge_repeats():
    with pytest.raises(ValueError, match="must be at least 1"):
        validate_judge_repeats(
            judge_repeats=0,
            skip_judge=False,
        )


def test_diagnostic_or_skipped_judge_allows_single_repeat():
    validate_judge_repeats(judge_repeats=1, skip_judge=False)
    validate_judge_repeats(judge_repeats=1, skip_judge=True)
