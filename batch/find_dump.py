"""Find the newest dump file that download.py has saved.

How to use: from find_dump import find_newest_dump
"""
import pathlib
import sys

import config


def find_newest_dump():
    folder = pathlib.Path(config.RAW_FOLDER)
    # Names start with the month (2026-11), so alphabetical order is also date order.
    dump_files = sorted(folder.glob("*.tsv.bz2"))
    if len(dump_files) == 0:
        sys.exit(f"No dump in {folder}. Run batch/download.py first.")
    # Use one file only. Each dump holds the full history, so two would double the edits.
    return str(dump_files[-1])
