# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Development/source-checkout launcher for MXLIFF Toolkit."""

from pathlib import Path
import sys

SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mxliff_toolkit.main import main

if __name__ == "__main__":
    main()
