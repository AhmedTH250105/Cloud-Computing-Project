import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS_FILE = PROJECT_DIR / "results" / "file_processing_results.csv"
REPORTS_DIR = PROJECT_DIR / "reports"
DATASET_ORDER = ("small", "medium", "large")
ENVIRONMENTS = ("Native Python", "Docker", "WebAssembly")
MEASUREMENTS = {
    "Function_Execution_Time_ms": (
        "File Processing Function Execution Time",
        "Function execution time (ms)",
        "file_function_execution.png",
    ),
    "End_to_End_Time_ms": (
        "File Processing End-to-End Execution Time",
        "End-to-end execution time (ms)",
        "file_end_to_end.png",
    ),
}


def load_results(results_file):
    required_columns = {
        "Dataset",
        "File_Size_bytes",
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
    file_sizes = {}
    hashes_by_dataset = defaultdict(set)

    with results_file.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing_columns = required_columns - set(reader.fieldnames or [])
        if missing_columns:
            raise ValueError(
                f"Missing required CSV columns: {', '.join(sorted(missing_columns))}"
            )

        for row in reader:
            dataset = row["Dataset"]
            environment = row["Environment"]
            if environment not in ENVIRONMENTS:
                raise ValueError(f"Unknown environment in CSV: {environment}")

            file_sizes[dataset] = int(row["File_Size_bytes"])
            hashes_by_dataset[dataset].add(row["Result_SHA256"])
            for column in MEASUREMENTS:
                results[dataset][environment][column].append(float(row[column]))

    if not results:
        raise ValueError(f"No benchmark results found in {results_file}")

    for dataset, environments in results.items():
        if len(hashes_by_dataset[dataset]) != 1:
            raise ValueError(f"Result hashes do not match for dataset {dataset}")
        for environment, measurements in environments.items():
            for column, values in measurements.items():
                if len(values) < 2:
                    raise ValueError(
                        f"At least two measurements are required for {dataset}, "
                        f"{environment} ({column})"
                    )

    return results, file_sizes


def print_statistics(results):
    for column, (_, ylabel, _) in MEASUREMENTS.items():
        print(f"\n{ylabel.upper()}")
        print("-" * 105)
        print(
            f"{'Dataset':<15}"
            f"{'Environment':<20}"
            f"{'Runs':>6}"
            f"{'Average':>14}"
            f"{'Median':>14}"
            f"{'Minimum':>14}"
            f"{'Maximum':>14}"
            f"{'Std Dev':>14}"
        )
        print("-" * 105)

        for dataset in DATASET_ORDER:
            if dataset not in results:
                continue
            for environment in ENVIRONMENTS:
                values = results[dataset][environment][column]
                print(
                    f"{dataset:<15}"
                    f"{environment:<20}"
                    f"{len(values):>6}"
                    f"{statistics.mean(values):>14.3f}"
                    f"{statistics.median(values):>14.3f}"
                    f"{min(values):>14.3f}"
                    f"{max(values):>14.3f}"
                    f"{statistics.stdev(values):>14.3f}"
                )
        print("-" * 105)


def plot_measurement(results, file_sizes, column, title, ylabel, filename):
    datasets = [dataset for dataset in DATASET_ORDER if dataset in results]
    labels = [
        f"{dataset}\n({file_sizes[dataset] / (1024 * 1024):.2f} MiB)"
        for dataset in datasets
    ]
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
            statistics.mean(results[dataset][environment][column])
            for dataset in datasets
        ]
        deviations = [
            statistics.stdev(results[dataset][environment][column])
            for dataset in datasets
        ]
        axis.errorbar(
            range(len(datasets)),
            means,
            yerr=deviations,
            label=environment,
            color=colors[environment],
            marker=markers[environment],
            linewidth=2,
            capsize=5,
        )

    axis.set_title(title, fontsize=15, pad=14)
    axis.set_xlabel("Text file dataset")
    axis.set_ylabel(ylabel)
    axis.set_xticks(range(len(datasets)), labels)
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
    parser = argparse.ArgumentParser(
        description="Analyze file-processing benchmark results."
    )
    parser.add_argument(
        "results_file",
        nargs="?",
        type=Path,
        default=RESULTS_FILE,
        help=f"CSV file to analyze (default: {RESULTS_FILE})",
    )
    args = parser.parse_args()

    results_file = args.results_file.resolve()
    if not results_file.is_file():
        raise FileNotFoundError(f"Results CSV not found: {results_file}")

    results, file_sizes = load_results(results_file)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    print_statistics(results)

    is_default_results = results_file == RESULTS_FILE.resolve()
    output_prefix = (
        "file"
        if is_default_results
        else results_file.stem.removesuffix("_results")
    )
    for column, (title, ylabel, filename) in MEASUREMENTS.items():
        plot_measurement(
            results,
            file_sizes,
            column,
            title,
            ylabel,
            filename if is_default_results else f"{output_prefix}_{filename[5:]}",
        )


if __name__ == "__main__":
    main()
