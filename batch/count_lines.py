"""Count the lines in the raw dump without Spark, to check Spark's own count.

How to run: docker compose exec spark python3 batch/count_lines.py
"""
import bz2

from find_dump import find_newest_dump

BLOCK_SIZE = 1024 * 1024  # 1 MB at a time keeps memory use small


def count_lines(path):
    line_count = 0
    with bz2.open(path, "rb") as dump:
        while True:
            block = dump.read(BLOCK_SIZE)
            if not block:
                break
            # Every line ends with one newline, so counting newlines counts lines.
            line_count = line_count + block.count(b"\n")
    return line_count


dump_path = find_newest_dump()
print(f"Counting {dump_path} without Spark")
print(f"Lines counted: {count_lines(dump_path):,}")
