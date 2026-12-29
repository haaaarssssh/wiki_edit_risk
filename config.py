"""All project settings live here, so a change is made in one place only.

How to use: other files write "import config" and then "config.WIKI".
"""

WIKI = "simplewiki"
# The web address of the same wiki. Change both lines together.
WIKI_DOMAIN = "simple.wikipedia.org"

RAW_FOLDER = f"data/raw/{WIKI}"
EDITS_FOLDER = f"data/clean/edits/{WIKI}"
TABLES_FOLDER = f"data/tables/{WIKI}"

DUMP_BASE_URL = "https://dumps.wikimedia.org/other/mediawiki_history"

# Wikimedia asks every program to say what it is, so they can contact or block bad ones.
USER_AGENT = "wiki-edit-risk/0.1 (student data engineering project)"

# A new dump appears a few days after a month ends, so the newest month may be missing.
MONTHS_TO_TRY = 4

MODEL_FOLDER = f"data/models/{WIKI}"

# Train on the oldest edits, choose the threshold on newer ones, and test on the newest.
TRAIN_START = "2022-01-01"
VALIDATION_START = "2025-07-01"
TEST_START = "2026-01-01"

# MLflow keeps its list of runs in this small database file.
MLFLOW_DATABASE = "sqlite:///data/mlflow/mlflow.db"

# The live stream of edits from all wikis, and our copy of it in Kafka.
STREAM_URL = "https://stream.wikimedia.org/v2/stream/recentchange"
KAFKA_SERVER = "kafka:9092"
KAFKA_TOPIC = f"edits-{WIKI}"
LIVE_FOLDER = f"data/live/{WIKI}"
SCORED_FOLDER = f"{LIVE_FOLDER}/scored"
CHECKPOINT_FOLDER = f"{LIVE_FOLDER}/checkpoint"
OUTCOMES_FOLDER = f"{LIVE_FOLDER}/outcomes"

# Our label is "reverted within 48 hours", so an edit cannot be checked earlier.
HOURS_BEFORE_CHECK = 48
