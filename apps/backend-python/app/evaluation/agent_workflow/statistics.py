from __future__ import annotations

import math
import random
from typing import Callable, Iterable


def bootstrap_ci(
    values: list[float],
    *,
    statistic: Callable[[list[float]], float] | None = None,
    samples: int = 1000,
    seed: int = 20260717,
) -> list[float] | None:
    if not values:
        return None
    statistic = statistic or (lambda items: sum(items) / len(items))
    if len(values) == 1:
        value = round(statistic(values), 4)
        return [value, value]
    rng = random.Random(seed)
    estimates = sorted(
        statistic([values[rng.randrange(len(values))] for _ in values])
        for _ in range(samples)
    )
    lower = estimates[int(0.025 * (samples - 1))]
    upper = estimates[int(0.975 * (samples - 1))]
    return [round(lower, 4), round(upper, 4)]


def metric_rate(values: Iterable[bool | None]) -> dict:
    materialized = list(values)
    applicable = [value for value in materialized if value is not None]
    numeric = [1.0 if value else 0.0 for value in applicable]
    numerator = sum(1 for value in applicable if value)
    denominator = len(applicable)
    return {
        "value": round(numerator / denominator, 4) if denominator else None,
        "numerator": numerator,
        "denominator": denominator,
        "skipped_count": len(materialized) - denominator,
        "ci95": wilson_score_ci(numerator=numerator, denominator=denominator),
    }


def wilson_score_ci(*, numerator: int, denominator: int, z: float = 1.959963984540054) -> list[float] | None:
    """Wilson score interval for a binomial proportion, including 0/n and n/n."""

    if denominator <= 0:
        return None
    proportion = numerator / denominator
    z_squared = z * z
    denominator_adjustment = 1 + z_squared / denominator
    centre = (proportion + z_squared / (2 * denominator)) / denominator_adjustment
    margin = (
        z
        * math.sqrt(
            proportion * (1 - proportion) / denominator
            + z_squared / (4 * denominator * denominator)
        )
        / denominator_adjustment
    )
    return [round(max(0.0, centre - margin), 4), round(min(1.0, centre + margin), 4)]


def metric_mean(values: Iterable[float | int | None]) -> dict:
    materialized = list(values)
    applicable = [float(value) for value in materialized if value is not None]
    return {
        "value": round(sum(applicable) / len(applicable), 4) if applicable else None,
        "count": len(applicable),
        "skipped_count": len(materialized) - len(applicable),
        "ci95": bootstrap_ci(applicable),
    }
