"""Build both parts for a stage, run the checks, save."""
import os

import FreeCAD as App

from . import checks, female, male
from .lib import new_doc, params_sheet

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _make(part, builder, stage, n, overrides, suffix):
    doc = new_doc("dupont_%dv_%s%s" % (n, part, suffix))
    ov = dict(overrides or {})
    ov["N"] = n
    params_sheet(doc, ov)
    builder.build(doc, stage)
    doc.recompute()
    return doc


def main(stage, n=4, overrides=None, save=True, suffix=None):
    """Build, check and (save=True) save cad/dupont_{n}v_{female|male}.FCStd.

    Document names: with save=True always the real names (an override such as the measured
    clr_x goes into the real files). With save=False and overrides the suffix "_tmp" keeps
    the main documents open. Nested check runs pass their own suffix ("_chk") so they do
    not close the documents of the run that calls them.
    """
    if suffix is None:
        suffix = "_tmp" if (overrides and not save) else ""
    assert not (save and suffix), "saved documents use the real names, not %r" % suffix
    f = _make("female", female, stage, n, overrides, suffix)
    m = _make("male", male, stage, n, overrides, suffix)
    for k in range(1, stage + 1):
        checks.STAGES[k](f, m)
    if save:
        for doc in (f, m):
            _save(doc)
    print("STAGE %d N=%d PASS" % (stage, n))
    return f, m


def _save(doc):
    os.makedirs(CAD_DIR, exist_ok=True)
    doc.recompute()           # the checks call solve() on sketches; leave nothing touched
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    assert not bad, "%s: invalid objects before save: %s" % (doc.Name, bad)
    path = os.path.join(CAD_DIR, doc.Name + ".FCStd")
    doc.saveAs(path)
    print("saved", path)
