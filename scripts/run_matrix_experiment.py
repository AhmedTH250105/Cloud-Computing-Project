import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
BENCHMARK_FILE = PROJECT_DIR / "benchmarks" / "matrix_multiplication.py"
DATA_DIR = PROJECT_DIR / "data" / "input"
RESULTS_FILE = PROJECT_DIR / "results" / "matrix_multiplication_results.csv"
SIZES = (20, 50, 100)
REPETITIONS = 5
ENVIRONMENTS = ("Native Python", "Docker", "WebAssembly")
EXECUTION_TIME_PATTERN = re.compile(r"Execution Time:\s*([\d.]+)\s*ms")
RESULT_HASH_PATTERN = re.compile(r"Result SHA256:\s*([0-9a-f]{64})")


def build_command(environment, size):
    input_name = f"matrix_{size}.json"
    if environment == "Native Python":
        return [
            sys.executable,
            str(BENCHMARK_FILE),
            str(DATA_DIR / input_name),
        ]
    if environment == "Docker":
        return [
            "docker",
            "run",
            "--rm",
            "hello-world-docker",
            "python",
            "benchmarks/matrix_multiplication.py",
            f"data/input/{input_name}",
        ]
    return [
        "wasi-python",
        "run",
        "--grant",
        f"/data/input={DATA_DIR}",
        "--stdin",
        str(BENCHMARK_FILE),
        "--",
        "-",
        f"/data/input/{input_name}",
    ]


def get_output(environment, process):
    if process.returncode != 0:
        raise RuntimeError(
            f"{environment} failed with exit code {process.returncode}:\n"
            f"{process.stderr}"
        )

    if environment != "WebAssembly":
        return process.stdout

    try:
        response = json.loads(process.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Invalid WebAssembly response: {process.stdout}") from error

    if response.get("trapped") or response.get("exit_code") != 0:
        raise RuntimeError(
            f"WebAssembly execution failed: {response.get('stderr', '')}"
        )
    return response.get("stdout", "")


def parse_result(environment, output):
    time_match = EXECUTION_TIME_PATTERN.search(output)
    hash_match = RESULT_HASH_PATTERN.search(output)
    if time_match is None or hash_match is None:
        raise RuntimeError(
            f"Could not parse benchmark output from {environment}:\n{output}"
        )
    return float(time_match.group(1)), hash_match.group(1)


def run_experiments():
    rows = []
    expected_hashes = {}

    for size in SIZES:
        dataset_file = DATA_DIR / f"matrix_{size}.json"
        if not dataset_file.is_file():
            raise FileNotFoundError(
                f"Missing {dataset_file}; run scripts/generate_matrix_data.py first"
            )

        print(f"\nMatrix size {size}x{size}")
        for environment in ENVIRONMENTS:
            print(f"Testing {environment}...")
            command = build_command(environment, size)

            for repetition in range(1, REPETITIONS + 1):
                start_time = time.perf_counter()
                process = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    cwd=PROJECT_DIR,
                )
                end_to_end_time = (time.perf_counter() - start_time) * 1000
                output = get_output(environment, process)
                function_time, result_hash = parse_result(environment, output)

                expected_hash = expected_hashes.setdefault(size, result_hash)
                if result_hash != expected_hash:
                    raise RuntimeError(
                        f"Result mismatch for {environment}, size {size}: "
                        f"expected {expected_hash}, got {result_hash}"
                    )

                rows.append([
                    size,
                    environment,
                    repetition,
                    end_to_end_time,
                    function_time,
                    result_hash,
                ])
                print(
                    f"  Run {repetition}: "
                    f"end-to-end = {end_to_end_time:.3f} ms | "
                    f"function = {function_time:.3f} ms"
                )

    return rows


def main():
    rows = run_experiments()
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "Matrix_Size",
            "Environment",
            "Repetition",
            "End_to_End_Time_ms",
            "Function_Execution_Time_ms",
            "Result_SHA256",
        ])
        writer.writerows(rows)

    print(f"\nAll matrix multiplication experiments passed.")
    print(f"Results saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
