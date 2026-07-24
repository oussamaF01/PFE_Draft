# Statistical analysis tool

The values in `data/evaluation_results_template.csv` are synthetic examples
used only to demonstrate the required format. They are not experimental
results and must not be copied into the thesis.

Create one row per complete evaluation episode and controller. Every
`scenario`/`seed`/`episode` combination must have exactly two rows:
`standard_a3` and `proposed`.

Run the four primary metrics with:

```bash
python3 scripts/statistical_analysis.py \
  data/evaluation_results.csv \
  --output-dir statistical_output
```

The command creates:

- `statistical_output/summary.csv`, containing all estimates and test results;
- `statistical_output/summary.tex`, containing a LaTeX table body.

To analyze additional metrics:

```bash
python3 scripts/statistical_analysis.py \
  data/evaluation_results.csv \
  --metrics load_variance maximum_cell_load overload_ratio \
    sla_violation_ratio throughput_satisfaction \
  --higher-is-better throughput_satisfaction
```

The tool validates all matched pairs, calculates 95% confidence intervals,
selects a paired t-test or Wilcoxon signed-rank test using the paired
differences, calculates the corresponding effect size, and applies the Holm
correction across all requested metrics.

Use at least several independent scenario--seed pairs. Repeated evaluation of
one trained checkpoint measures simulator uncertainty, not variation across
RL training runs.

## Generate synthetic test data

To exercise the pipeline before real simulator exports are available:

```bash
python3 scripts/generate_synthetic_evaluation.py
python3 scripts/statistical_analysis.py \
  data/synthetic_evaluation_results.csv \
  --output-dir statistical_output/synthetic
```

The generated dataset is deterministic by default and contains 10 matched
runs for each of the four scenario classes. It is synthetic test data, not
experimental evidence.
