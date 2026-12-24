
"""
Zippto Night Owl
Automated Cloud Data Initialization
"""

from pathlib import Path
import sys
import subprocess
import zipfile
import shutil
import threading

import requests


ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
WAREHOUSE = ROOT / "data/warehouse"
DASHBOARD = ROOT / "dashboard/data"

DATASET_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/"
    "uploaded/1797833337810-zippto_night_owl_v1.1.zip"
)

ZIP_PATH = RAW / "zippto_dataset.zip"

MAX_DOWNLOAD_BYTES = 100 * 1024**2
MAX_EXTRACT_BYTES = 100 * 1024**2

LOCK = threading.Lock()

REQUIRED_RAW_FILES = [
    "README.md",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "customers.csv",
    "experiment_assignment.csv",
    "orders.csv",
    "questions.md",
    "riders.csv",
    "stores.csv"
]

REQUIRED_DASHBOARD_FILES = [
    "analytics_cube.parquet",
    "customer_frequency.parquet",
    "store_night_ledger.parquet"
]


def create_directories():

    for directory in [
        RAW,
        PROCESSED,
        WAREHOUSE,
        DASHBOARD
    ]:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )


def dashboard_ready():

    return all(
        (DASHBOARD / name).is_file()
        and (DASHBOARD / name).stat().st_size > 0
        for name in REQUIRED_DASHBOARD_FILES
    )


def download_dataset():

    if ZIP_PATH.exists() and zipfile.is_zipfile(ZIP_PATH):

        print("Dataset archive already available.")
        return

    print("Downloading official Zippto dataset...")

    temporary = ZIP_PATH.with_suffix(".part")

    try:

        with requests.get(
            DATASET_URL,
            stream=True,
            timeout=(15, 120)
        ) as response:

            response.raise_for_status()

            downloaded = 0

            with temporary.open("wb") as file:

                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):

                    downloaded += len(chunk)

                    if downloaded > MAX_DOWNLOAD_BYTES:

                        raise ValueError(
                            "Dataset exceeds download limit."
                        )

                    file.write(chunk)

        if not zipfile.is_zipfile(temporary):

            raise ValueError(
                "Downloaded file is not a valid ZIP archive."
            )

        temporary.replace(ZIP_PATH)

    finally:

        temporary.unlink(missing_ok=True)

    print("Dataset download completed.")


def extract_dataset():

    print("Validating dataset archive...")

    with zipfile.ZipFile(ZIP_PATH) as archive:

        names = archive.namelist()

        if len(names) != len(set(names)):

            raise ValueError(
                "Duplicate archive filenames detected."
            )

        missing = set(REQUIRED_RAW_FILES) - set(names)

        if missing:

            raise ValueError(
                f"Missing dataset files: {missing}"
            )

        total_size = sum(
            archive.getinfo(name).file_size
            for name in REQUIRED_RAW_FILES
        )

        if total_size > MAX_EXTRACT_BYTES:

            raise ValueError(
                "Archive exceeds extraction limit."
            )

        for name in REQUIRED_RAW_FILES:

            with archive.open(name) as source:

                with (RAW / name).open("wb") as target:

                    shutil.copyfileobj(source, target)

    print("Dataset extraction completed.")


def run_pipeline(script):

    print(f"\nRunning {script}...")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "src" / script)
        ],
        cwd=ROOT,
        check=True,
        timeout=600
    )

    print(f"{script}: COMPLETED")


def initialize_data(force=False):

    with LOCK:

        create_directories()

        if dashboard_ready() and not force:

            print("Dashboard data already available.")
            return True

        print("\nZIPPTO DATA INITIALIZATION")

        try:

            download_dataset()

            extract_dataset()

            run_pipeline("data_cleaning.py")

            run_pipeline("build_warehouse.py")

            run_pipeline("prepare_dashboard_data.py")

            if not dashboard_ready():

                raise RuntimeError(
                    "Dashboard files were not generated."
                )

        except Exception:

            for name in REQUIRED_DASHBOARD_FILES:

                (DASHBOARD / name).unlink(
                    missing_ok=True
                )

            raise

        print("\nDATA INITIALIZATION: PASS")

        return True


if __name__ == "__main__":

    initialize_data(
        force="--force" in sys.argv
    )
