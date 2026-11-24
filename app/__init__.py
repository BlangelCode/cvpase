from pathlib import Path

nueva_carpeta = Path(__file__).resolve().parents[1] / "output"
nueva_carpeta.mkdir(parents=True, exist_ok=True)