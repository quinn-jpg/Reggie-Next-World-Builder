import json
import os, os.path
import shutil
import sys

import PyInstaller.__main__


########################################################################
############################### Constants ##############################
########################################################################

PROJECT_NAME = 'Reggie! Next'
FULL_PROJECT_NAME = 'Reggie! Next Level Editor'
PROJECT_VERSION = '4.9.0'

WIN_ICON = os.path.join('reggiedata', 'win_icon.ico')
MAC_ICON = os.path.join('reggiedata', 'reggie.icns')
MAC_BUNDLE_IDENTIFIER = 'ca.chronometry.reggie'

SCRIPT_FILE = 'reggie.py'
DATA_FOLDERS = ['reggiedata', 'reggieextras']
DATA_FILES = ['readme.md', 'license.txt', 'lz11.py', 'patch_koopatlas.py', 'worldmap.py', 'worldmap_dialogs.py']
