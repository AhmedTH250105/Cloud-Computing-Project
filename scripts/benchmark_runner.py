import subprocess
import time
import csv
import sys
import os
import json
import re

# Number of experiment repetitions
REPETITIONS = 10

# Project directory
PROJECT_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Results file
RESULTS_FILE = os.path.join(
    PROJECT_DIR,
    "results",
    "mandelbrot_results.csv"
)

# Commands for each environment
commands = {
    "Native Python": [
        sys.executable,
        os.path.join(PROJECT_DIR, "benchmarks", "mandelbrot.py")
    ],

    "Docker": [
        "docker",
        "run",
        "--rm",
        "hello-world-docker",
        "python",
        "benchmarks/mandelbrot.py"
    ],

    "WebAssembly": [
        "wasi-python",
        "run",
        "--stdin",
        os.path.join(PROJECT_DIR, "benchmarks", "mandelbrot.py"),
        "--",
        "-"
    ]
}

results = []

print("Starting Mandelbrot benchmark experiments...\n")

for environment, command in commands.items():

    print(f"Testing {environment}...")

    for repetition in range(1, REPETITIONS + 1):

        start_time = time.perf_counter()

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=PROJECT_DIR
        )

        end_time = time.perf_counter()

        end_to_end_time = (end_time - start_time) * 1000

        if process.returncode != 0:
            print(f"Error in {environment}:")
            print(process.stderr)
            sys.exit(1)

        # Extract the program output
        output = process.stdout

        # WebAssembly returns its output inside JSON
        if environment == "WebAssembly":
            wasm_response = json.loads(process.stdout)
            output = wasm_response["stdout"]

        # Extract internal execution time
        match = re.search(
            r"Execution Time:\s*([\d.]+)\s*ms",
            output
        )

        if match is None:
            print("Could not find execution time!")
            print(output)
            sys.exit(1)

        function_time = float(match.group(1))

        # Verify benchmark result
        if "Result: 1129616" not in output:
            print(f"Incorrect result in {environment}!")
            print(output)
            sys.exit(1)

        results.append([
            environment,
            repetition,
            end_to_end_time,
            function_time
        ])

        print(
            f"  Run {repetition}: "
            f"End-to-end = {end_to_end_time:.3f} ms | "
            f"Function = {function_time:.3f} ms"
        )

    print()

# Save results to CSV
with open(RESULTS_FILE, "w", newline="") as file:

    writer = csv.writer(file)

    writer.writerow([
        "Environment",
        "Repetition",
        "End_to_End_Time_ms",
        "Function_Execution_Time_ms"
    ])

    writer.writerows(results)

print("All Mandelbrot experiments completed successfully!")
print(f"Results saved to: {RESULTS_FILE}")