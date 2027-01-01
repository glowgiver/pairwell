"""Colour icons, read from scripts/icons/<folder>/*.svg for the build to inline.

food/ is from github.com/iconi-to/free-food (MIT, licence beside the files);
skin/ was drawn for Pairwell. Inlined so the pages stay offline and make no
external request.
"""

import glob
import os

BASE = os.path.join(os.path.dirname(__file__), "icons")

# The MIT terms ask for the notice in every copy, and a built page is a copy.
FOOD_NOTICE = open(os.path.join(BASE, "food", "LICENSE"), encoding="utf-8").read().strip()


def icon_set(folder):
    out = {}
    for p in sorted(glob.glob(os.path.join(BASE, folder, "*.svg"))):
        svg = open(p, encoding="utf-8").read().strip()
        out[os.path.splitext(os.path.basename(p))[0]] = svg.replace(
            ' xmlns="http://www.w3.org/2000/svg"', "")
    return out
