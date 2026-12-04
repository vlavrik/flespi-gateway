"""Sphinx configuration for the flespi-gateway documentation."""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT))

_init = (ROOT / 'flespi_gateway' / '__init__.py').read_text()

project = 'flespi-gateway'
author = 'Vladimir Lavrik'
copyright = '2021-2026 Vladimir Lavrik'
release = re.search(r"__version__ = '([^']+)'", _init).group(1)
version = release

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.intersphinx',
    'sphinx.ext.viewcode',
    'numpydoc',
]

language = 'en'
master_doc = 'index'
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

autodoc_member_order = 'bysource'
numpydoc_show_class_members = False
intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
    'requests': ('https://requests.readthedocs.io/en/latest/', None),
}

html_theme = 'sphinx_rtd_theme'
