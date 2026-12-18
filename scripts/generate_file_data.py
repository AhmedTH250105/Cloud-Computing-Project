import json
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "input"
DATASETS = {
    "small": 100 * 1024,
    "medium": 1024 * 1024,
    "large": 5 * 1024 * 1024,
}
LINE_TEMPLATE = "Cloud edge benchmark line 489: Python Docker and WebAssembly.\n"


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    metadata = {
        "benchmark": "file_processing",
        "encoding": "utf-8",
        "datasets": {},
    }

    for name, target_bytes in DATASETS.items():
        output_file = DATA_DIR / f"text_{name}.txt"
        with output_file.open("w", encoding="utf-8", newline="\n") as file:
            written_bytes = 0
            while written_bytes < target_bytes:
                remaining = target_bytes - written_bytes
                text = LINE_TEMPLATE if remaining >= len(LINE_TEMPLATE) else "x" * remaining
                file.write(text)
                written_bytes += len(text.encode("utf-8"))

        actual_bytes = output_file.stat().st_size
        line_count = sum(1 for _ in output_file.open("r", encoding="utf-8"))
        metadata["datasets"][name] = {
            "file": output_file.name,
            "target_bytes": target_bytes,
            "actual_bytes": actual_bytes,
            "line_count": line_count,
        }
        print(f"Generated {output_file} ({actual_bytes} bytes)")

    metadata_file = DATA_DIR / "file_processing_metadata.json"
    metadata_file.write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {metadata_file}")


if __name__ == "__main__":
    main()
