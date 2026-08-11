# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Application metadata and shared constants."""

from pathlib import Path
import os

APP_NAME = "MXLIFF Toolkit"
VERSION = "2.1.0"
AUTHOR = "Edwal Rospigliosi"
WEBSITE = "https://edwalrospigliosi.com"
GITHUB_URL = "https://github.com/Edwal-Rospigliosi/mxliff-toolkit"
LICENSE_NAME = "GNU General Public License v3.0 or later"

# Keep user data outside the source tree.
CONFIG_DIR = Path(os.getenv("APPDATA", Path.home())) / "MXLIFFToolkit"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "history.json"

# Legacy location used by MXLIFF Stats Companion. config.py can read it as a
# fallback so existing users do not lose their settings after the rename.
LEGACY_CONFIG_DIR = Path(os.getenv("APPDATA", Path.home())) / "MXLIFFStatsCompanion"
LEGACY_CONFIG_FILE = LEGACY_CONFIG_DIR / "config.json"
LEGACY_HISTORY_FILE = LEGACY_CONFIG_DIR / "history.json"

MS_NS = "http://www.memsource.com/mxlf/2.0"

MATCH_BUCKET_ORDER = [
    "Context match",
    "100%",
    "95–99%",
    "85–94%",
    "75–84%",
    "50–74%",
    "New / no TM",
    "Non-translatable",
]
