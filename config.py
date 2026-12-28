"""All project settings live here, so a change is made in one place only.

How to use: other files write "import config" and then "config.WIKI".
"""

WIKI = "simplewiki"

RAW_FOLDER = f"data/raw/{WIKI}"
EDITS_FOLDER = f"data/clean/edits/{WIKI}"
TABLES_FOLDER = f"data/tables/{WIKI}"

DUMP_BASE_URL = "https://dumps.wikimedia.org/other/mediawiki_history"

# Wikimedia asks every program to say what it is, so they can contact or block bad ones.
USER_AGENT = "wiki-edit-risk/0.1 (student data engineering project)"

# A new dump appears a few days after a month ends, so the newest month may be missing.
MONTHS_TO_TRY = 4
