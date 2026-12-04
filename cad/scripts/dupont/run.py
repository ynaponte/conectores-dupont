"""Build both parts for a stage, run the checks, save."""
import os

from . import checks, female, male
from .lib import new_doc, params_sheet

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _make(part, builder, stage, n, overrides):
    doc = new_doc("dupont_%dv_%s" % (n, part))
    ov = dict(overrides or {})
    ov["N"] = n
    params_sheet(doc, ov)
    builder.build(doc, stage)
    doc.recompute()
    return doc


def main(stage, n=4, overrides=None, save=True):
    f = _make("female", female, stage, n, overrides)
    m = _make("male", male, stage, n, overrides)
    for k in range(1, stage + 1):
        checks.STAGES[k](f, m)
    if save:
        os.makedirs(CAD_DIR, exist_ok=True)
        for doc in (f, m):
            path = os.path.join(CAD_DIR, doc.Name + ".FCStd")
            doc.saveAs(path)
            print("saved", path)
    print("STAGE %d N=%d PASS" % (stage, n))
    return f, m
