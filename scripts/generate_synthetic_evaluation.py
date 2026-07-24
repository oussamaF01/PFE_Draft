#!/usr/bin/env python3
"""Generate reproducible synthetic paired evaluation data.

These values are for testing the statistical pipeline and drafting figures.
They are not experimental evidence and must not be presented as measured
controller performance.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path


SCENARIOS = {
    # metric means for Standard A3 and fractional improvement for Proposed
    "balanced": {
        "load_variance": (0.020, 0.08),
        "maximum_cell_load": (0.84, 0.02),
        "overload_ratio": (0.025, 0.10),
        "sla_violation_ratio": (0.035, 0.08),
    },
    "single_overload": {
        "load_variance": (0.115, 0.40),
        "maximum_cell_load": (1.13, 0.13),
        "overload_ratio": (0.68, 0.58),
        "sla_violation_ratio": (0.125, 0.36),
    },
    "slice_overload": {
        "load_variance": (0.090, 0.30),
        "maximum_cell_load": (1.07, 0.09),
        "overload_ratio": (0.48, 0.45),
        "sla_violation_ratio": (0.165, 0.44),
    },
    "mixed_traffic": {
        "load_variance": (0.080, 0.28),
        "maximum_cell_load": (1.05, 0.08),
        "overload_ratio": (0.42, 0.40),
        "sla_violation_ratio": (0.140, 0.34),
    },
}

NOISE = {
    "load_variance": 0.010,
    "maximum_cell_load": 0.025,
    "overload_ratio": 0.050,
    "sla_violation_ratio": 0.015,
}


def bounded(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def generate_value(
    rng: random.Random,
    metric: str,
    baseline_mean: float,
    improvement: float,
    difficulty: float,
) -> tuple[float, float]:
    noise = NOISE[metric]
    baseline = baseline_mean + difficulty * noise + rng.gauss(0.0, noise * 0.45)
    realized_improvement = bounded(
        improvement + rng.gauss(0.0, 0.035),
        0.0,
        0.75,
    )
    proposed = baseline * (1.0 - realized_improvement)
    proposed += rng.gauss(0.0, noise * 0.22)

    if metric in {"overload_ratio", "sla_violation_ratio"}:
        baseline = bounded(baseline, 0.0, 1.0)
        proposed = bounded(proposed, 0.0, 1.0)
    else:
        baseline = max(0.0, baseline)
        proposed = max(0.0, proposed)
    return baseline, proposed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs-per-scenario",
        type=int,
        default=10,
        help="Matched scenario-seed pairs per scenario (default: 10)",
    )
    parser.add_argument("--random-seed", type=int, default=42)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/synthetic_evaluation_results.csv"),
    )
    arguments = parser.parse_args()
    if arguments.runs_per_scenario < 2:
        parser.error("--runs-per-scenario must be at least 2")

    rng = random.Random(arguments.random_seed)
    rows: list[dict[str, str | int | float]] = []
    seed = 1000
    for scenario, definitions in SCENARIOS.items():
        for episode in range(1, arguments.runs_per_scenario + 1):
            difficulty = rng.gauss(0.0, 1.0)
            baseline_values: dict[str, float] = {}
            proposed_values: dict[str, float] = {}
            for metric, (baseline_mean, improvement) in definitions.items():
                baseline, proposed = generate_value(
                    rng, metric, baseline_mean, improvement, difficulty
                )
                baseline_values[metric] = baseline
                proposed_values[metric] = proposed
            common = {"scenario": scenario, "seed": seed, "episode": episode}
            rows.append(
                {**common, "method": "standard_a3", **baseline_values}
            )
            rows.append({**common, "method": "proposed", **proposed_values})
            seed += 1

    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "scenario",
        "seed",
        "episode",
        "method",
        "load_variance",
        "maximum_cell_load",
        "overload_ratio",
        "sla_violation_ratio",
    ]
    with arguments.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: f"{value:.6f}" if isinstance(value, float) else value
                    for key, value in row.items()
                }
            )
    print(
        f"Wrote {len(rows)} rows ({len(rows) // 2} matched pairs) "
        f"to {arguments.output}"
    )
    print("WARNING: synthetic test data; not experimental evidence.")


if __name__ == "__main__":
    main()
