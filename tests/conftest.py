import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The plugins are plain packages inside plugins/<category>/; import them as `routing`,
# `mail`, `agenda` without Hermes. `private` is its own category because its plugins are
# symlinked into one profile only -- see docs/decisions/0006.
sys.path.insert(0, str(ROOT / "plugins" / "trismegistos"))
sys.path.insert(0, str(ROOT / "plugins" / "private"))
