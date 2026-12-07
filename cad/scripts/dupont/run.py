"""Build both parts for a stage, run the checks, save; export the saved parts as STL."""
import os

import FreeCAD as App

from . import checks, female, male
from .lib import new_doc, params_sheet, shape

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STL_DIR = os.path.normpath(os.path.join(CAD_DIR, "..", "stl"))
LINEAR_DEFLECTION = 0.01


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


def _saved_doc(name):
    """The saved document cad/<name>.FCStd (the open one if it is that file)."""
    path = os.path.join(CAD_DIR, name + ".FCStd")
    assert os.path.isfile(path), path
    if name in App.listDocuments():
        d = App.getDocument(name)
        assert os.path.normcase(os.path.normpath(d.FileName)) == os.path.normcase(path), \
            (d.FileName, path)
        return d
    return App.openDocument(path)


def export(n=4):
    """Write stl/dupont_{n}v_{female|male}.stl from the saved documents, in the model
    orientation and position (the 45 degree roll is a slicer step). Asserts that each
    mesh, and the file read back, is one closed manifold with the size of the body."""
    import Mesh
    import MeshPart
    os.makedirs(STL_DIR, exist_ok=True)
    for part in ("female", "male"):
        name = "dupont_%dv_%s" % (n, part)
        shp = shape(_saved_doc(name))
        assert shp.isValid() and len(shp.Solids) == 1, "%s: body not one valid solid" % name
        bb = shp.BoundBox
        mesh = MeshPart.meshFromShape(Shape=shp, LinearDeflection=LINEAR_DEFLECTION,
                                      Relative=False)
        path = os.path.join(STL_DIR, name + ".stl")
        mesh.write(path)
        back = Mesh.Mesh(path)
        for mm, what in ((mesh, "mesh"), (back, "file")):
            mb = mm.BoundBox
            assert mm.isSolid(), "%s %s: not closed" % (name, what)
            assert not mm.hasNonManifolds(), "%s %s: non-manifold" % (name, what)
            assert not mm.hasSelfIntersections(), "%s %s: self-intersections" % (name, what)
            assert mm.countComponents() == 1, "%s %s: more than one piece" % (name, what)
            got = (mb.XMin, mb.XMax, mb.YMin, mb.YMax, mb.ZMin, mb.ZMax)
            want = (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)
            assert all(abs(a - b) < 1e-3 for a, b in zip(got, want)), (name, what, got, want)
            assert abs(mm.Volume - shp.Volume) < 1e-3*shp.Volume, (name, what, "volume", mm.Volume)
        assert back.CountFacets == mesh.CountFacets, name
        print("stl %s: %d facets, bbox %.2f x %.2f x %.2f, volume %.1f mm3"
              % (name, mesh.CountFacets, bb.XLength, bb.YLength, bb.ZLength, mesh.Volume))
    print("EXPORT PASS")


def _save(doc):
    os.makedirs(CAD_DIR, exist_ok=True)
    doc.recompute()           # the checks call solve() on sketches; leave nothing touched
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    assert not bad, "%s: invalid objects before save: %s" % (doc.Name, bad)
    path = os.path.join(CAD_DIR, doc.Name + ".FCStd")
    doc.saveAs(path)
    print("saved", path)
