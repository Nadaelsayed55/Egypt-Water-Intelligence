"""Central paths and constants (all relative to the project root, so it runs anywhere)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
ASSETS = ROOT / "assets"

RAW_FILES = {
    "agriculture": "Agriculture_Clean_General.csv",
    "water": "Water_Clean.csv",
    "climate": "Climate_Cleaned.csv",
    "electricity_sources": "Electricity_sources_clean.csv",
    "electricity_export": "Electricty_export.csv",
    "economic": "Economic_Clean.csv",
}

# Chronological split (documented in reports/model_report.md)
TRAIN_END = 2017      # train: earliest usable year .. 2017
VAL_YEARS = (2018, 2020)   # validation: 2018-2020
TEST_YEARS = (2021, 2023)  # test (most recent): 2021-2023

# Design colours taken from the user's dashboard reference images
NAVY = "#0B2A4A"
BLUE = "#1F6FB2"
LIGHT_BLUE = "#7FB7E6"
GOLD = "#D4A63A"
