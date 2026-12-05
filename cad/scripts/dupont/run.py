"""Build both parts for a stage, run the checks, save."""
import os

from . import checks, coupon, female, male
from .lib import new_doc, params_sheet

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _make(part, builder, stage, n, overrides):
    # With overrides (a check rebuild), "_tmp" keeps the main documents open.
    doc = new_doc("dupont_%dv_%s%s" % (n, part, "_tmp" if overrides else ""))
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


def coupons(save=True):
    """Tolerance coupon (three bodies, cad/coupon.FCStd) and latch coupon pair
    (cad/coupon_latch_female.FCStd, cad/coupon_latch_male.FCStd)."""
    doc = new_doc("coupon")
    for clr in coupon.CLEARANCES:
        coupon.build(doc, clr)
    doc.recompute()
    checks.coupon(doc)
    f, m = coupon.build_latch()
    checks.latch(f, m)
    if save:
        for d in (doc, f, m):
            _save(d)
    print("COUPONS PASS")
    return doc, f, m
