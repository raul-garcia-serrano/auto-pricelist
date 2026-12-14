import sys
from pathlib import Path


def asset_path(name: str) -> str:
    """Resolve an asset both in development and inside a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return str(base / "auto_pricelist" / "assets" / name)
