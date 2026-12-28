"""Download the newest edit-history dump for the wiki named in config.py.

How to run: docker compose exec spark python3 batch/download.py
"""
import datetime
import pathlib
import sys
import urllib.error
import urllib.request

import config

BLOCK_SIZE = 1024 * 1024  # read 1 MB at a time, because the whole file may not fit in memory


def list_recent_months():
    """Return the last few finished months as text like 2026-11, newest first."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    first_of_month = today.replace(day=1)
    months = []
    for _ in range(config.MONTHS_TO_TRY):
        last_of_previous_month = first_of_month - datetime.timedelta(days=1)
        first_of_month = last_of_previous_month.replace(day=1)
        months.append(first_of_month.strftime("%Y-%m"))
    return months


def open_dump(month):
    """Open the dump of one month. Return None if Wikimedia does not have it."""
    file_name = f"{month}.{config.WIKI}.all-time.tsv.bz2"
    url = f"{config.DUMP_BASE_URL}/{month}/{config.WIKI}/{file_name}"
    request = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
    try:
        return urllib.request.urlopen(request, timeout=60)
    except urllib.error.HTTPError as error:
        # 404 means "not found", which is normal here. Any other error is a real problem.
        if error.code == 404:
            return None
        raise


def save_dump(response, target, expected_size):
    """Save to a .part file first, so a half download never looks like a finished one."""
    partial = target.with_suffix(".part")
    saved_size = 0
    next_report = 10
    with open(partial, "wb") as output:
        while True:
            block = response.read(BLOCK_SIZE)
            if not block:
                break
            output.write(block)
            saved_size = saved_size + len(block)
            percent = 100 * saved_size / expected_size
            if percent >= next_report:
                print(f"  {next_report}%")
                next_report = next_report + 10

    if saved_size != expected_size:
        sys.exit(f"Got {saved_size} of {expected_size} bytes. Run the command again.")
    partial.replace(target)


def main():
    folder = pathlib.Path(config.RAW_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)

    for month in list_recent_months():
        response = open_dump(month)
        if response is None:
            print(f"{month}: no all-time file, trying an older month")
            continue

        target = folder / f"{month}.tsv.bz2"
        expected_size = int(response.headers["Content-Length"])
        if target.exists() and target.stat().st_size == expected_size:
            print(f"Already downloaded: {target}")
        else:
            print(f"Downloading {month} for {config.WIKI}: {expected_size:,} bytes")
            save_dump(response, target, expected_size)
            print(f"Saved {target}")
        response.close()
        return

    # Large wikis are split by year or month. Choosing years is a decision for a person.
    print("No all-time file found. This wiki may be split into smaller files.")
    sys.exit(f"Look for the file sizes here: {config.DUMP_BASE_URL}/")


if __name__ == "__main__":
    main()
