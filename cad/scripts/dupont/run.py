"""Build both parts for a stage, run the checks, save."""
import os

import FreeCAD as App

from . import checks, coupon, female, male
from .lib import new_doc, params_sheet

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STL_DIR = os.path.normpath(os.path.join(CAD_DIR, "..", "stl"))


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


# Test prints: the coupons and the 4-way male (its tongues are on no coupon).
EXPORT_TEST = ("coupon", "coupon_latch_female", "coupon_latch_male", "dupont_4v_male")
LINEAR_DEFLECTION = 0.01


def _saved_doc(name):
    """The saved document cad/<name>.FCStd (the open one if it is that file)."""
    path = os.path.join(CAD_DIR, name + ".FCStd")
    assert os.path.isfile(path), path
    if name in App.listDocuments():
        d = App.getDocument(name)
        assert os.path.normcase(os.path.normpath(d.FileName)) == os.path.normcase(path), (d.FileName, path)
        return d
    return App.openDocument(path)


def export_test():
    """Write stl/<name>.stl for EXPORT_TEST. All bodies of a document go into one file
    (coupon.stl: three bodies). Print orientation is kept (floor down); each mesh is only
    moved so that ZMin = 0. Asserts: closed (isSolid), no non-manifolds, ZMin = 0, height
    unchanged; the file is read back and checked again."""
    import Mesh
    import MeshPart
    import Part
    os.makedirs(STL_DIR, exist_ok=True)
    for name in EXPORT_TEST:
        d = _saved_doc(name)
        shapes = [o.Shape.copy() for o in d.Objects if o.TypeId == "PartDesign::Body"]
        assert shapes, name
        for s in shapes:
            assert s.isValid() and len(s.Solids) == 1, "%s: body not one valid solid" % name
        shp = shapes[0] if len(shapes) == 1 else Part.makeCompound(shapes)
        bb0 = shp.BoundBox
        shp.translate(App.Vector(0, 0, -bb0.ZMin))
        mesh = MeshPart.meshFromShape(Shape=shp, LinearDeflection=LINEAR_DEFLECTION, Relative=False)
        path = os.path.join(STL_DIR, name + ".stl")
        mesh.write(path)
        back = Mesh.Mesh(path)
        for mm, what in ((mesh, "mesh"), (back, "file")):
            mb = mm.BoundBox
            assert mm.isSolid(), "%s %s: not closed" % (name, what)
            assert not mm.hasNonManifolds(), "%s %s: non-manifold" % (name, what)
            assert abs(mb.ZMin) < 1e-3, "%s %s: ZMin %.4f" % (name, what, mb.ZMin)
            assert abs(mb.ZLength - bb0.ZLength) < 1e-3, "%s %s: height changed" % (name, what)
            assert abs(mb.XLength - bb0.XLength) < 1e-3 and abs(mb.YLength - bb0.YLength) < 1e-3, \
                "%s %s: footprint changed" % (name, what)
        assert back.CountFacets == mesh.CountFacets, name
        print("stl %s: %d bodies, %d facets, bbox %.2f x %.2f x %.2f (ZMin was %.2f)"
              % (path, len(shapes), mesh.CountFacets, bb0.XLength, bb0.YLength, bb0.ZLength, bb0.ZMin))
    print("EXPORT TEST PASS")
