from __future__ import annotations

import sys


def main() -> int:
    try:
        from pc_client.gui_app import main as gui_main
    except ImportError as exc:
        print(
            "PySide6 is required to run the GUI. Install dependencies with: "
            "python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        print(f"Import error: {exc}", file=sys.stderr)
        return 1

    return gui_main()


if __name__ == "__main__":
    raise SystemExit(main())
