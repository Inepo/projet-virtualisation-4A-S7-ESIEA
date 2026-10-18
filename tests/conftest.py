import sys
from pathlib import Path

# Permet aux tests d'importer app.py et analytics.py qui sont dans app/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
