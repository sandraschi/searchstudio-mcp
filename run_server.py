"""Entry point of the bundled backend exe (PyInstaller).

HTTP backend when the desktop shell starts it (SEARCHSTUDIO_TAURI=1), stdio MCP
server otherwise.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))


def main() -> int:
    # The default data folder is relative to the working directory, which is not
    # writable or not stable for an installed app.
    local = os.environ.get("LOCALAPPDATA")
    if local and not os.environ.get("SUPER_SEARCH_DATA_DIR", "").strip():
        os.environ["SUPER_SEARCH_DATA_DIR"] = str(
            Path(local) / "com.sandraschi.searchstudio" / "data"
        )

    from super_search_mcp.__main__ import main as run

    return run(["--serve"] if os.environ.get("SEARCHSTUDIO_TAURI") else [])


if __name__ == "__main__":
    sys.exit(main())
