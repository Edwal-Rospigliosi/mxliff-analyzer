"""
Application constants.
"""

from pathlib import Path
import os

APP_NAME = "MXLIFF Toolkit"
VERSION = "1.0.0"

AUTHOR = "Edwal Rospigliosi"
WEBSITE = "https://edwalrospigliosi.com"
LICENSE_NAME = "GPL-3.0"

CONFIG_DIR = Path(os.getenv("APPDATA", Path.home())) / "MXLIFFToolkit"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "history.json"

MS_NS = "http://www.memsource.com/mxlf/2.0"