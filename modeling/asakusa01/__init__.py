"""asakusa01 N◎VA Asakusa: layout -> Blender sectors -> Resonite bundles.

pytest covers the pure Python layers (``uv run pytest``). Blender runs through
``resoloop blender run modeling/asakusa01/build.py``.
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SEED = 261010
STOREY = 3.2   # floor height of the Nakamise mixed-use buildings; their facade textures repeat on it
