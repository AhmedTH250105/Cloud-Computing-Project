import hashlib
import json
import sys
import time
from pathlib import Path


def process_file(input_file):
    text = Path(input_file).read_text(encoding="utf-8")
    lines = text.splitlines()
    words = text.split()
    character_count = len(text)
    word_count = len(words)
    line_count = len(lines)
    content_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

    return {
        "character_count": character_count,
        "word_count": word_count,
        "line_count": line_count,
        "content_sha256": content_sha256,
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: file_processing.py <text-file>")

    input_file = sys.argv[1]
    start_time = time.perf_counter()
    result = process_file(input_file)
    execution_time = (time.perf_counter() - start_time) * 1000

    summary = json.dumps(result, sort_keys=True, separators=(",", ":"))
    result_sha256 = hashlib.sha256(summary.encode("utf-8")).hexdigest()

    print("File processing benchmark completed!")
    print("Line Count:", result["line_count"])
    print("Word Count:", result["word_count"])
    print("Character Count:", result["character_count"])
    print("Content SHA256:", result["content_sha256"])
    print("Result SHA256:", result_sha256)
    print(f"Execution Time: {execution_time:.3f} ms")


if __name__ == "__main__":
    main()
