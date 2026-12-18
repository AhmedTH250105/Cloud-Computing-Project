import csv
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS_FILE = PROJECT_DIR / "results" / "mandelbrot_results.csv"
REPORTS_DIR = PROJECT_DIR / "reports"

MEASUREMENTS = {
    "Function_Execution_Time_ms": (
        "Mandelbrot Function Execution Time",
        "Function execution time (ms)",
        "mandelbrot_function_execution.png",
    ),
    "End_to_End_Time_ms": (
        "Mandelbrot End-to-End Execution Time",
        "End-to-end execution time (ms)",
        "mandelbrot_end_to_end.png",
    ),
}


def load_results():
    required_columns = {"Environment", *MEASUREMENTS}
    results = {}

    with RESULTS_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing_columns = required_columns - set(reader.fieldnames or [])
        if missing_columns:
            raise ValueError(
                f"Missing required CSV columns: {', '.join(sorted(missing_columns))}"
            )

        for row in reader:
            environment = row["Environment"]
            if not environment:
                raise ValueError("CSV contains a row with an empty environment")
            results.setdefault(environment, {column: [] for column in MEASUREMENTS})

            for column in MEASUREMENTS:
                results[environment][column].append(float(row[column]))

    if not results:
        raise ValueError(f"No benchmark results found in {RESULTS_FILE}")

    for environment, measurements in results.items():
        for column, values in measurements.items():
            if len(values) < 2:
                raise ValueError(
                    f"At least two measurements are required for "
                    f"{environment} ({column})"
                )

    return results


def create_plot(results, column, title, ylabel, filename):
    environments = list(results)
    averages = [
        statistics.mean(results[environment][column])
        for environment in environments
    ]
    deviations = [
        statistics.stdev(results[environment][column])
        for environment in environments
    ]

    figure, axis = plt.subplots(figsize=(9, 5.5))
    bars = axis.bar(
        environments,
        averages,
        yerr=deviations,
        capsize=6,
        color=["#4C78A8", "#F58518", "#54A24B"][:len(environments)],
        edgecolor="#333333",
        linewidth=0.7,
    )

    axis.set_title(title, fontsize=15, pad=14)
    axis.set_ylabel(ylabel)
    axis.set_xlabel("Execution environment")
    axis.grid(axis="y", linestyle="--", alpha=0.35)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.set_ylim(
        bottom=0,
        top=max(
            avg + deviation
            for avg, deviation in zip(averages, deviations)
        ) * 1.2,
    )
    axis.text(
        0.99,
        0.98,
        "Bars = mean; error bars = ±1 sample SD",
        transform=axis.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        color="#555555",
    )

    for bar, average, deviation in zip(bars, averages, deviations):
        axis.annotate(
            f"{average:.1f}",
            (bar.get_x() + bar.get_width() / 2, average + deviation),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    figure.tight_layout()
    output_file = REPORTS_DIR / filename
    figure.savefig(output_file, dpi=200, bbox_inches="tight")
    plt.close(figure)
    print(f"Saved {output_file}")


def main():
    results = load_results()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    for column, (title, ylabel, filename) in MEASUREMENTS.items():
        create_plot(results, column, title, ylabel, filename)


if __name__ == "__main__":
    main()
