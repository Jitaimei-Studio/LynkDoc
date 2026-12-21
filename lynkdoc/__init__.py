"""LynkDoc - a lightweight static documentation site builder.

The public entry point is ``main.py`` located at the repository root.  This
package holds the implementation split into small, focused modules:

``config``       load / merge / normalise ``config.json``
``frontmatter``  a tiny YAML subset parser used for Markdown front matter
``highlight``    dependency-free syntax highlighter
``markdown``     Markdown -> HTML pipeline (containers, code fences, links)
``site``         source scanning, routes, sidebar, prev/next, build driver
``render``       HTML page templates and static asset output
"""

import pathlib

__version__ = "0.1.26122101"
__author__ = "Jitaimei Studio"
__url__ = "https://github.com/Jitaimei-Studio/LynkDoc"
__license__ = "MIT"

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
