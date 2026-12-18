import hashlib
import json
import sys
import time
from pathlib import Path


def load_matrices(input_file):
    with Path(input_file).open(encoding="utf-8") as file:
        dataset = json.load(file)

    size = dataset.get("size")
    matrix_a = dataset.get("matrix_a")
    matrix_b = dataset.get("matrix_b")

    if not isinstance(size, int) or size <= 0:
        raise ValueError("Dataset size must be a positive integer")

    for name, matrix in (("matrix_a", matrix_a), ("matrix_b", matrix_b)):
        if (
            not isinstance(matrix, list)
            or len(matrix) != size
            or any(not isinstance(row, list) or len(row) != size for row in matrix)
        ):
            raise ValueError(f"{name} must be a {size}x{size} matrix")

    return matrix_a, matrix_b, size


def multiply_matrices(matrix_a, matrix_b, size):
    result = [[0] * size for _ in range(size)]

    for row in range(size):
        for inner in range(size):
            value = matrix_a[row][inner]
            for column in range(size):
                result[row][column] += value * matrix_b[inner][column]

    return result


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: matrix_multiplication.py <dataset.json>")

    matrix_a, matrix_b, size = load_matrices(sys.argv[1])

    start_time = time.perf_counter()
    result = multiply_matrices(matrix_a, matrix_b, size)
    execution_time = (time.perf_counter() - start_time) * 1000

    serialized_result = json.dumps(result, separators=(",", ":")).encode("utf-8")
    result_hash = hashlib.sha256(serialized_result).hexdigest()

    print(f"Matrix multiplication completed ({size}x{size})!")
    print("Result SHA256:", result_hash)
    print(f"Execution Time: {execution_time:.3f} ms")


if __name__ == "__main__":
    main()
