import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
BENCHMARK_FILE = PROJECT_DIR / "benchmarks" / "file_processing.py"
DATA_DIR = PROJECT_DIR / "data" / "input"
RESULTS_FILE = PROJECT_DIR / "results" / "file_processing_results.csv"
S3_RESULTS_FILE = PROJECT_DIR / "results" / "file_processing_s3_results.csv"
S3_TRANSFER_RESULTS_FILE = (
    PROJECT_DIR / "results" / "file_processing_s3_transfer_results.csv"
)
DATASETS = ("small", "medium", "large")
REPETITIONS = 5
ENVIRONMENTS = ("Native Python", "Docker", "WebAssembly")
RESULT_COLUMNS = [
    "Dataset",
    "File_Size_bytes",
    "Environment",
    "Repetition",
    "End_to_End_Time_ms",
    "Function_Execution_Time_ms",
    "Result_SHA256",
]
EXECUTION_TIME_PATTERN = re.compile(r"Execution Time:\s*([\d.]+)\s*ms")
RESULT_HASH_PATTERN = re.compile(r"Result SHA256:\s*([0-9a-f]{64})")


def build_command(environment, dataset_name, data_dir=DATA_DIR, docker_mount=False):
    input_name = f"text_{dataset_name}.txt"
    if environment == "Native Python":
        return [
            sys.executable,
            str(BENCHMARK_FILE),
            str(data_dir / input_name),
        ]
    if environment == "Docker":
        command = ["docker", "run", "--rm"]
        if docker_mount:
            command.extend([
                "--mount",
                f"type=bind,source={data_dir.resolve()},target=/data/input,readonly",
            ])
        command.extend([
            "hello-world-docker",
            "python",
            "benchmarks/file_processing.py",
            f"/data/input/{input_name}" if docker_mount else f"data/input/{input_name}",
        ])
        return command
    return [
        "wasi-python",
        "run",
        "--grant",
        f"/data/input={data_dir}",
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


def run_experiments(data_dir=DATA_DIR, docker_mount=False):
    rows = []
    expected_hashes = {}

    for dataset_name in DATASETS:
        dataset_file = data_dir / f"text_{dataset_name}.txt"
        if not dataset_file.is_file():
            raise FileNotFoundError(
                f"Missing {dataset_file}; run scripts/generate_file_data.py first"
            )

        print(f"\nFile dataset: {dataset_name} ({dataset_file.stat().st_size} bytes)")
        for environment in ENVIRONMENTS:
            print(f"Testing {environment}...")
            command = build_command(
                environment, dataset_name, data_dir, docker_mount
            )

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

                expected_hash = expected_hashes.setdefault(dataset_name, result_hash)
                if result_hash != expected_hash:
                    raise RuntimeError(
                        f"Result mismatch for {environment}, dataset {dataset_name}: "
                        f"expected {expected_hash}, got {result_hash}"
                    )

                rows.append(
                    [
                        dataset_name,
                        dataset_file.stat().st_size,
                        environment,
                        repetition,
                        end_to_end_time,
                        function_time,
                        result_hash,
                    ]
                )
                print(
                    f"  Run {repetition}: "
                    f"end-to-end = {end_to_end_time:.3f} ms | "
                    f"function = {function_time:.3f} ms"
                )

    return rows


def save_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)


def run_s3_experiments(bucket, region):
    try:
        import boto3
    except ImportError as error:
        raise RuntimeError(
            "boto3 is required for S3 mode; install it with "
            "'python -m pip install boto3'"
        ) from error

    s3 = boto3.client("s3", region_name=region)
    transfer_rows = []
    with tempfile.TemporaryDirectory(prefix="file-processing-s3-") as temp_dir:
        data_dir = Path(temp_dir)
        for dataset_name in DATASETS:
            input_name = f"text_{dataset_name}.txt"
            local_file = data_dir / input_name
            object_key = f"raw/{input_name}"

            start_time = time.perf_counter()
            s3.download_file(bucket, object_key, str(local_file))
            download_time = (time.perf_counter() - start_time) * 1000
            content_hash = hashlib.sha256(local_file.read_bytes()).hexdigest()
            transfer_rows.append(
                [
                    dataset_name,
                    object_key,
                    local_file.stat().st_size,
                    download_time,
                    content_hash,
                ]
            )
            print(
                f"Downloaded s3://{bucket}/{object_key}: "
                f"{local_file.stat().st_size} bytes in {download_time:.3f} ms"
            )

        rows = run_experiments(data_dir, docker_mount=True)

    save_csv(S3_RESULTS_FILE, RESULT_COLUMNS, rows)
    save_csv(
        S3_TRANSFER_RESULTS_FILE,
        [
            "Dataset",
            "S3_Object_Key",
            "File_Size_bytes",
            "S3_Download_Time_ms",
            "Input_SHA256",
        ],
        transfer_rows,
    )

    s3.upload_file(
        str(S3_RESULTS_FILE),
        bucket,
        "results/file_processing_s3_results.csv",
    )
    s3.upload_file(
        str(S3_TRANSFER_RESULTS_FILE),
        bucket,
        "results/file_processing_s3_transfer_results.csv",
    )
    print("\nAll S3-backed file-processing experiments passed.")
    print(
        f"Benchmark results uploaded to "
        f"s3://{bucket}/results/file_processing_s3_results.csv"
    )
    print(
        f"S3 input transfer timings uploaded to "
        f"s3://{bucket}/results/file_processing_s3_transfer_results.csv"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Run file-processing benchmarks locally or with S3 inputs."
    )
    parser.add_argument(
        "--s3-bucket",
        help="Read input files from raw/ and upload results to results/ in this bucket.",
    )
    parser.add_argument("--aws-region", default="eu-north-1")
    args = parser.parse_args()

    if args.s3_bucket:
        run_s3_experiments(args.s3_bucket, args.aws_region)
        return

    rows = run_experiments()
    save_csv(RESULTS_FILE, RESULT_COLUMNS, rows)
    print("\nAll file-processing experiments passed.")
    print(f"Results saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
