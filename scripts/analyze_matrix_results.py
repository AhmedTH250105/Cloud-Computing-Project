import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS_FILE = PROJECT_DIR / "results" / "matrix_multiplication_results.csv"
REPORTS_DIR = PROJECT_DIR / "reports"
ENVIRONMENTS = ("Native Python", "Docker", "WebAssembly")
MEASUREMENTS = {
    "Function_Execution_Time_ms": (
        "Matrix Multiplication Function Execution Time",
        "Function execution time (ms)",
        "matrix_function_execution.png",
    ),
    "End_to_End_Time_ms": (
        "Matrix Multiplication End-to-End Execution Time",
        "End-to-end execution time (ms)",
        "matrix_end_to_end.png",
    ),
}


def load_results():
    required_columns = {
        "Matrix_Size",
        "Environment",
        "Result_SHA256",
        *MEASUREMENTS,
    }
    results = defaultdict(
        lambda: {
            environment: {column: [] for column in MEASUREMENTS}
            for environment in ENVIRONMENTS
        }
    )
    hashes_by_size = defaultdict(set)

    with RESULTS_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing_columns = required_columns - set(reader.fieldnames or [])
        if missing_columns:
            raise ValueError(
                f"Missing required CSV columns: {', '.join(sorted(missing_columns))}"
            )

        for row in reader:
            size = int(row["Matrix_Size"])
            environment = row["Environment"]
            if environment not in ENVIRONMENTS:
                raise ValueError(f"Unknown environment in CSV: {environment}")
            hashes_by_size[size].add(row["Result_SHA256"])

            for column in MEASUREMENTS:
                results[size][environment][column].append(float(row[column]))

    if not results:
        raise ValueError(f"No benchmark results found in {RESULTS_FILE}")

    for size, environments in results.items():
        if len(hashes_by_size[size]) != 1:
            raise ValueError(f"Result hashes do not match for matrix size {size}")
        for environment, measurements in environments.items():
            for column, values in measurements.items():
                if len(values) < 2:
                    raise ValueError(
                        f"At least two measurements are required for size {size}, "
                        f"{environment} ({column})"
                    )

    return results


def print_statistics(results):
    for column, (_, ylabel, _) in MEASUREMENTS.items():
        print(f"\n{ylabel.upper()}")
        print("-" * 105)
        print(
            f"{'Matrix size':<15}"
            f"{'Environment':<20}"
            f"{'Runs':>6}"
            f"{'Average':>14}"
            f"{'Median':>14}"
            f"{'Minimum':>14}"
            f"{'Maximum':>14}"
            f"{'Std Dev':>14}"
        )
        print("-" * 105)

        for size in sorted(results):
            for environment in ENVIRONMENTS:
                values = results[size][environment][column]
                print(
                    f"{f'{size}x{size}':<15}"
                    f"{environment:<20}"
                    f"{len(values):>6}"
                    f"{statistics.mean(values):>14.3f}"
                    f"{statistics.median(values):>14.3f}"
                    f"{min(values):>14.3f}"
                    f"{max(values):>14.3f}"
                    f"{statistics.stdev(values):>14.3f}"
                )
        print("-" * 105)


def plot_measurement(results, column, title, ylabel, filename):
    sizes = sorted(results)
    colors = {
        "Native Python": "#4C78A8",
        "Docker": "#F58518",
        "WebAssembly": "#54A24B",
    }
    markers = {
        "Native Python": "o",
        "Docker": "s",
        "WebAssembly": "^",
    }
    figure, axis = plt.subplots(figsize=(9, 5.5))

    for environment in ENVIRONMENTS:
        means = [
            statistics.mean(results[size][environment][column])
            for size in sizes
        ]
        deviations = [
            statistics.stdev(results[size][environment][column])
            for size in sizes
        ]
        axis.errorbar(
            sizes,
            means,
            yerr=deviations,
            label=environment,
            color=colors[environment],
            marker=markers[environment],
            linewidth=2,
            capsize=5,
        )

    axis.set_title(title, fontsize=15, pad=14)
    axis.set_xlabel("Square matrix dimensions")
    axis.set_ylabel(ylabel)
    axis.set_xticks(sizes, [f"{size}x{size}" for size in sizes])
    axis.grid(axis="y", linestyle="--", alpha=0.35)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False)
    axis.text(
        0.99,
        0.98,
        "Points = mean; error bars = ±1 sample SD",
        transform=axis.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        color="#555555",
    )

    figure.tight_layout()
    output_file = REPORTS_DIR / filename
    figure.savefig(output_file, dpi=200, bbox_inches="tight")
    plt.close(figure)
    print(f"Saved {output_file}")


def main():
    results = load_results()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    print_statistics(results)

    for column, (title, ylabel, filename) in MEASUREMENTS.items():
        plot_measurement(results, column, title, ylabel, filename)


if __name__ == "__main__":
    main()
