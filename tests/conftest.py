"""Settings for all tests. pytest reads this file by itself before it runs any test.

How to run the tests: docker compose exec spark python3 -m pytest
"""
import os

# Two cores and little memory are enough for a few rows. This must be set before Spark starts.
os.environ["PYSPARK_SUBMIT_ARGS"] = "--master local[2] --driver-memory 700m pyspark-shell"
