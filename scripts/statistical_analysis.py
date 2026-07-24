#!/usr/bin/env python3
"""Paired statistical analysis for the thesis evaluation results.

Input format (long CSV):
    scenario,seed,episode,method,<metric columns...>

Each scenario/seed/episode must occur once for method "standard_a3" and once
for method "proposed". The script writes a machine-readable CSV and a LaTeX
table. It has no third-party dependencies.
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DEFAULT_METRICS = (
    "load_variance",
    "maximum_cell_load",
    "overload_ratio",
    "sla_violation_ratio",
)
LOWER_IS_BETTER = set(DEFAULT_METRICS)
METHODS = ("standard_a3", "proposed")


@dataclass
class MetricResult:
    metric: str
    n: int
    baseline_mean: float
    baseline_ci_low: float
    baseline_ci_high: float
    proposed_mean: float
    proposed_ci_low: float
    proposed_ci_high: float
    difference_mean: float
    difference_ci_low: float
    difference_ci_high: float
    relative_improvement_pct: float | None
    test: str
    p_raw: float
    p_holm: float = math.nan
    effect_name: str = ""
    effect_size: float = math.nan


def beta_continued_fraction(a: float, b: float, x: float) -> float:
    max_iterations = 300
    epsilon = 3e-14
    tiny = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = tiny if abs(d) < tiny else d
    d = 1.0 / d
    result = d
    for iteration in range(1, max_iterations + 1):
        m2 = 2 * iteration
        aa = iteration * (b - iteration) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        result *= d * c
        aa = -(a + iteration) * (qab + iteration) * x / (
            (a + m2) * (qap + m2)
        )
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        result *= delta
        if abs(delta - 1.0) <= epsilon:
            return result
    raise ArithmeticError("Incomplete beta calculation did not converge")


def regularized_beta(x: float, a: float, b: float) -> float:
    if not 0.0 <= x <= 1.0:
        raise ValueError("x must lie in [0, 1]")
    if x in (0.0, 1.0):
        return x
    front = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return front * beta_continued_fraction(a, b, x) / a
    return 1.0 - front * beta_continued_fraction(b, a, 1.0 - x) / b


def student_t_cdf(value: float, degrees_freedom: int) -> float:
    if degrees_freedom <= 0:
        raise ValueError("degrees of freedom must be positive")
    if value == 0:
        return 0.5
    x = degrees_freedom / (degrees_freedom + value * value)
    tail = 0.5 * regularized_beta(x, degrees_freedom / 2.0, 0.5)
    return 1.0 - tail if value > 0 else tail


def student_t_quantile(probability: float, degrees_freedom: int) -> float:
    if not 0.0 < probability < 1.0:
        raise ValueError("probability must lie in (0, 1)")
    if probability < 0.5:
        return -student_t_quantile(1.0 - probability, degrees_freedom)
    low, high = 0.0, 1.0
    while student_t_cdf(high, degrees_freedom) < probability:
        high *= 2.0
    for _ in range(100):
        midpoint = (low + high) / 2.0
        if student_t_cdf(midpoint, degrees_freedom) < probability:
            low = midpoint
        else:
            high = midpoint
    return (low + high) / 2.0


def mean_ci(values: list[float]) -> tuple[float, float, float]:
    if len(values) < 2:
        raise ValueError("At least two paired evaluation units are required")
    mean = statistics.fmean(values)
    standard_error = statistics.stdev(values) / math.sqrt(len(values))
    critical = student_t_quantile(0.975, len(values) - 1)
    margin = critical * standard_error
    return mean, mean - margin, mean + margin


def percentile(sorted_values: list[float], probability: float) -> float:
    position = (len(sorted_values) - 1) * probability
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return sorted_values[low]
    fraction = position - low
    return sorted_values[low] * (1.0 - fraction) + sorted_values[high] * fraction


def is_approximately_symmetric_without_outliers(values: list[float]) -> bool:
    if len(values) < 3:
        return False
    standard_deviation = statistics.stdev(values)
    if standard_deviation == 0:
        return True
    mean = statistics.fmean(values)
    skewness = (
        len(values)
        / ((len(values) - 1) * (len(values) - 2))
        * sum(((value - mean) / standard_deviation) ** 3 for value in values)
    )
    ordered = sorted(values)
    q1 = percentile(ordered, 0.25)
    q3 = percentile(ordered, 0.75)
    iqr = q3 - q1
    has_outlier = iqr > 0 and any(
        value < q1 - 1.5 * iqr or value > q3 + 1.5 * iqr for value in values
    )
    return abs(skewness) <= 1.0 and not has_outlier


def paired_t_test(differences: list[float]) -> tuple[float, float]:
    mean = statistics.fmean(differences)
    standard_deviation = statistics.stdev(differences)
    if standard_deviation == 0:
        return (1.0, 0.0) if mean == 0 else (0.0, math.copysign(math.inf, mean))
    statistic = mean / (standard_deviation / math.sqrt(len(differences)))
    p_value = 2.0 * (1.0 - student_t_cdf(abs(statistic), len(differences) - 1))
    return max(0.0, min(1.0, p_value)), statistic


def average_ranks(values: list[float]) -> tuple[list[float], list[int]]:
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)
    tie_sizes: list[int] = []
    start = 0
    while start < len(indexed):
        end = start + 1
        while end < len(indexed) and indexed[end][1] == indexed[start][1]:
            end += 1
        average_rank = ((start + 1) + end) / 2.0
        for position in range(start, end):
            ranks[indexed[position][0]] = average_rank
        tie_sizes.append(end - start)
        start = end
    return ranks, tie_sizes


def wilcoxon_signed_rank(differences: list[float]) -> tuple[float, float]:
    nonzero = [value for value in differences if value != 0]
    if not nonzero:
        return 1.0, 0.0
    magnitudes = [abs(value) for value in nonzero]
    ranks, tie_sizes = average_ranks(magnitudes)
    positive = sum(rank for rank, value in zip(ranks, nonzero) if value > 0)
    negative = sum(rank for rank, value in zip(ranks, nonzero) if value < 0)
    total = positive + negative
    rank_biserial = (positive - negative) / total
    count = len(nonzero)
    expected = count * (count + 1) / 4.0
    tie_correction = sum(size**3 - size for size in tie_sizes)
    variance = (
        count * (count + 1) * (2 * count + 1) - tie_correction
    ) / 24.0
    if variance <= 0:
        return 1.0, rank_biserial
    distance = abs(positive - expected)
    corrected_distance = max(0.0, distance - 0.5)
    z_score = corrected_distance / math.sqrt(variance)
    p_value = math.erfc(z_score / math.sqrt(2.0))
    return max(0.0, min(1.0, p_value)), rank_biserial


def holm_adjust(results: list[MetricResult]) -> None:
    ordered = sorted(enumerate(results), key=lambda item: item[1].p_raw)
    running_maximum = 0.0
    total = len(results)
    for rank, (original_index, result) in enumerate(ordered):
        adjusted = min(1.0, (total - rank) * result.p_raw)
        running_maximum = max(running_maximum, adjusted)
        results[original_index].p_holm = running_maximum


def read_paired_data(
    path: Path, metrics: tuple[str, ...]
) -> dict[str, tuple[list[float], list[float]]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"scenario", "seed", "episode", "method", *metrics}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
        rows: dict[tuple[str, str, str], dict[str, dict[str, float]]] = {}
        for line_number, row in enumerate(reader, start=2):
            method = row["method"].strip().lower()
            if method not in METHODS:
                raise ValueError(
                    f"Line {line_number}: method must be one of {METHODS}, got {method!r}"
                )
            key = (row["scenario"].strip(), row["seed"].strip(), row["episode"].strip())
            if method in rows.setdefault(key, {}):
                raise ValueError(f"Line {line_number}: duplicate method for pair {key}")
            try:
                rows[key][method] = {metric: float(row[metric]) for metric in metrics}
            except ValueError as error:
                raise ValueError(f"Line {line_number}: non-numeric metric") from error
    incomplete = [key for key, methods in rows.items() if set(methods) != set(METHODS)]
    if incomplete:
        preview = ", ".join(map(str, incomplete[:3]))
        raise ValueError(f"Unmatched controller rows for: {preview}")
    pairs = {metric: ([], []) for metric in metrics}
    for key in sorted(rows):
        for metric in metrics:
            pairs[metric][0].append(rows[key]["standard_a3"][metric])
            pairs[metric][1].append(rows[key]["proposed"][metric])
    return pairs


def analyze(
    paired_data: dict[str, tuple[list[float], list[float]]],
    lower_is_better: set[str],
) -> list[MetricResult]:
    results: list[MetricResult] = []
    for metric, (baseline, proposed) in paired_data.items():
        differences = [
            proposed_value - baseline_value
            for baseline_value, proposed_value in zip(baseline, proposed)
        ]
        baseline_stats = mean_ci(baseline)
        proposed_stats = mean_ci(proposed)
        difference_stats = mean_ci(differences)
        if baseline_stats[0] == 0 or math.isclose(baseline_stats[0], 0.0, abs_tol=1e-12):
            relative_improvement = None
        elif metric in lower_is_better:
            relative_improvement = (
                100.0 * (baseline_stats[0] - proposed_stats[0]) / baseline_stats[0]
            )
        else:
            relative_improvement = (
                100.0 * (proposed_stats[0] - baseline_stats[0]) / baseline_stats[0]
            )
        if is_approximately_symmetric_without_outliers(differences):
            p_value, _ = paired_t_test(differences)
            standard_deviation = statistics.stdev(differences)
            effect = (
                difference_stats[0] / standard_deviation
                if standard_deviation
                else math.copysign(math.inf, difference_stats[0])
                if difference_stats[0]
                else 0.0
            )
            test, effect_name = "paired_t", "cohens_dz"
        else:
            p_value, effect = wilcoxon_signed_rank(differences)
            test, effect_name = "wilcoxon", "rank_biserial"
        results.append(
            MetricResult(
                metric=metric,
                n=len(differences),
                baseline_mean=baseline_stats[0],
                baseline_ci_low=baseline_stats[1],
                baseline_ci_high=baseline_stats[2],
                proposed_mean=proposed_stats[0],
                proposed_ci_low=proposed_stats[1],
                proposed_ci_high=proposed_stats[2],
                difference_mean=difference_stats[0],
                difference_ci_low=difference_stats[1],
                difference_ci_high=difference_stats[2],
                relative_improvement_pct=relative_improvement,
                test=test,
                p_raw=p_value,
                effect_name=effect_name,
                effect_size=effect,
            )
        )
    holm_adjust(results)
    return results


def format_number(value: float | None, digits: int = 4) -> str:
    if value is None:
        return "NA"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return f"{value:.{digits}f}"


def write_csv(path: Path, results: Iterable[MetricResult]) -> None:
    fields = list(MetricResult.__dataclass_fields__)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for result in results:
            writer.writerow(result.__dict__)


def latex_escape(text: str) -> str:
    return text.replace("_", r"\_")


def write_latex(path: Path, results: Iterable[MetricResult]) -> None:
    lines = [
        r"\begin{tabular}{lcccccc}",
        r"\hline",
        (
            r"Metric & Standard A3 & Proposed & Paired difference & "
            r"Improvement & Adjusted $p$ & Effect size \\"
        ),
        r"\hline",
    ]
    for result in results:
        improvement = (
            "NA"
            if result.relative_improvement_pct is None
            else f"{result.relative_improvement_pct:.2f}\\%"
        )
        lines.append(
            f"{latex_escape(result.metric)}"
            f" & {result.baseline_mean:.4f} "
            f"[{result.baseline_ci_low:.4f}, {result.baseline_ci_high:.4f}]"
            f" & {result.proposed_mean:.4f} "
            f"[{result.proposed_ci_low:.4f}, {result.proposed_ci_high:.4f}]"
            f" & {result.difference_mean:.4f} "
            f"[{result.difference_ci_low:.4f}, {result.difference_ci_high:.4f}]"
            f" & {improvement}"
            f" & {result.p_holm:.4g}"
            f" & {latex_escape(result.effect_name)}={result.effect_size:.3f}"
            r" \\"
        )
    lines.extend([r"\hline", r"\end{tabular}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path, help="Paired episode-level results")
    parser.add_argument(
        "--metrics",
        nargs="+",
        default=list(DEFAULT_METRICS),
        help="Metric columns to analyze",
    )
    parser.add_argument(
        "--higher-is-better",
        nargs="*",
        default=[],
        help="Metrics for which a larger value is preferable",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("statistical_output"),
        help="Directory for summary.csv and summary.tex",
    )
    return parser


def main() -> None:
    arguments = build_parser().parse_args()
    metrics = tuple(arguments.metrics)
    lower_is_better = set(metrics).difference(arguments.higher_is_better)
    paired_data = read_paired_data(arguments.input_csv, metrics)
    results = analyze(paired_data, lower_is_better)
    arguments.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = arguments.output_dir / "summary.csv"
    latex_path = arguments.output_dir / "summary.tex"
    write_csv(csv_path, results)
    write_latex(latex_path, results)
    print(f"Analyzed {results[0].n} paired evaluation units.")
    for result in results:
        print(
            f"{result.metric}: {result.test}, "
            f"mean difference={format_number(result.difference_mean)}, "
            f"Holm p={format_number(result.p_holm)}, "
            f"{result.effect_name}={format_number(result.effect_size)}"
        )
    print(f"Wrote {csv_path} and {latex_path}")


if __name__ == "__main__":
    main()
