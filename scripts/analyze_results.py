import csv
import statistics
import os

PROJECT_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

RESULTS_FILE = os.path.join(
    PROJECT_DIR,
    "results",
    "mandelbrot_results.csv"
)

results = {}

# Read CSV file
with open(RESULTS_FILE, "r") as file:

    reader = csv.DictReader(file)

    for row in reader:

        environment = row["Environment"]

        if environment not in results:
            results[environment] = {
                "end_to_end": [],
                "function": []
            }

        results[environment]["end_to_end"].append(
            float(row["End_to_End_Time_ms"])
        )

        results[environment]["function"].append(
            float(row["Function_Execution_Time_ms"])
        )


# Display statistics
for measurement in ["end_to_end", "function"]:

    if measurement == "end_to_end":
        print("\nEND-TO-END EXECUTION TIME")
    else:
        print("\nFUNCTION EXECUTION TIME")

    print("-" * 85)

    print(
        f"{'Environment':<20}"
        f"{'Average':<15}"
        f"{'Median':<15}"
        f"{'Minimum':<15}"
        f"{'Maximum':<15}"
        f"{'Std Dev':<15}"
    )

    print("-" * 85)

    for environment, values in results.items():

        times = values[measurement]

        average = statistics.mean(times)
        median = statistics.median(times)
        minimum = min(times)
        maximum = max(times)
        std_dev = statistics.stdev(times)

        print(
            f"{environment:<20}"
            f"{average:<15.3f}"
            f"{median:<15.3f}"
            f"{minimum:<15.3f}"
            f"{maximum:<15.3f}"
            f"{std_dev:<15.3f}"
        )

    print("-" * 85)