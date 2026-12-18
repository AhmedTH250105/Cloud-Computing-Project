import json
import random
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "input"
SIZES = (20, 50, 100)
BASE_SEED = 4892026
MIN_VALUE = 0
MAX_VALUE = 9


def generate_matrix(rng, size):
    return [
        [rng.randint(MIN_VALUE, MAX_VALUE) for _ in range(size)]
        for _ in range(size)
    ]


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for size in SIZES:
        seed = BASE_SEED + size
        rng = random.Random(seed)
        dataset = {
            "benchmark": "matrix_multiplication",
            "size": size,
            "seed": seed,
            "value_range": [MIN_VALUE, MAX_VALUE],
            "matrix_a": generate_matrix(rng, size),
            "matrix_b": generate_matrix(rng, size),
        }
        output_file = DATA_DIR / f"matrix_{size}.json"
        output_file.write_text(
            json.dumps(dataset, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Generated {output_file}")


if __name__ == "__main__":
    main()
