"""Build both parts for a stage, run the checks, save; export the saved parts as STL."""
import os
import shutil
import tempfile

import FreeCAD as App
import Part

from . import checks, female, male
from .lib import SHEET, new_doc, params_sheet, shape
from .params import FEMALE, FEMALE_EXTRA, MALE_ONLY

CAD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STL_DIR = os.path.normpath(os.path.join(CAD_DIR, "..", "stl"))
LINEAR_DEFLECTION = 0.01


def _make(part, builder, stage, n, overrides, suffix):
    doc = new_doc("dupont_%dv_%s%s" % (n, part, suffix))
    fem = part == "female"
    ov = dict(FEMALE if fem else {})
    ov.update(overrides or {})
    ov["N"] = n
    params_sheet(doc, ov, FEMALE_EXTRA if fem else None, MALE_ONLY if fem else ())
    builder.build(doc, stage)
    doc.recompute()
    return doc


def main(stage, n=4, overrides=None, save=("female",), suffix="_tmp"):
    """Build both parts, check them together and save cad/dupont_{n}v_{part}.FCStd for the
    parts in save.

    Document names: a saved part uses its real name (an override such as the measured clr_x
    goes into the real file). The other parts get the suffix, so that the user's documents
    stay open. Nested check runs pass their own suffix ("_chk") so they do not close the
    documents of the run that calls them.
    """
    assert set(save) <= {"female", "male"}, save
    assert suffix, "an unsaved part must not take the name of the real document"
    f, m = (_make(part, builder, stage, n, overrides, "" if part in save else suffix)
            for part, builder in (("female", female), ("male", male)))
    for k in range(1, stage + 1):
        checks.STAGES[k](f, m)
    for doc, part in ((f, "female"), (m, "male")):
        if part in save:
            _save(doc)
    print("STAGE %d N=%d PASS" % (stage, n))
    return f, m


# The stage-5 features of each part. The last one must be the Body tip. The male also has a
# Tabs body, whose tip is the second one.
STAGE5 = {
    "female": ("D5_F_tie_pocket", "D5_F_slit_chf_pocket", "D5_F_tip_chf_pocket",
               "D5_F_side_chf_pocket", "D5_F_front_chf_pocket"),
    "male": ("D5_M_tabs_pad", "D5_M_tabs_edge_pad", "D5_M_tie_pocket", "D5_M_tie_pos_pocket",
             "D5_M_mark_pad"),
}


def _check_stage5(doc, part, what):
    """Refuse a document with unrecomputed objects (a file keeps that state when it is
    saved without a recompute) or one that is not a stage-5 part."""
    bad = [o.Name for o in doc.Objects if set(o.State) & {"Touched", "Invalid", "Error"}]
    assert not bad, "%s: unrecomputed or invalid objects: %s" % (what, bad)
    for name in STAGE5[part]:
        o = doc.getObject(name)
        assert o is not None and not getattr(o, "Suppressed", False), (
            "%s: not a stage-5 part, no feature %s" % (what, name))
    tips = [("Body", STAGE5[part][-1])]
    if part == "male":
        tips.append(("Tabs", STAGE5[part][1]))
    else:
        assert doc.getObject("Tabs") is None, "%s: the female has no tabs" % what
    for body, last in tips:
        o = doc.getObject(body)
        tip = o and o.Tip
        assert tip is not None and tip.Name == last, (
            "%s: not a stage-5 part, the tip of %s is %s" % (what, body, tip and tip.Name))


def _signature(doc):
    """(texts, numbers) that two loads of the same part share: the Params cells and the
    size, place and topology of the body and of the tabs (if any)."""
    sh, shp = doc.getObject(SHEET), shape(doc)
    cells = sorted(c for c in sh.getUsedCells() if c.startswith("B"))
    texts = [(c, sh.getContents(c)) for c in cells]
    com, b = shp.Solids[0].CenterOfMass, shp.BoundBox
    numbers = [float(sh.get(c)) for c in cells]
    numbers += [shp.Volume, shp.Area, com.x, com.y, com.z,
                b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax,
                len(shp.Faces), len(shp.Edges), len(shp.Vertexes)]
    if doc.getObject("Tabs") is not None:
        tabs = doc.getObject("Tabs").Shape
        t = tabs.BoundBox
        numbers += [tabs.Volume, tabs.Area, len(tabs.Solids),
                    t.XMin, t.XMax, t.YMin, t.YMax, t.ZMin, t.ZMax]
    return texts, numbers


def _same(a, b):
    return (a[0] == b[0] and len(a[1]) == len(b[1])
            and all(abs(x - y) < 1e-6 for x, y in zip(a[1], b[1])))


def _saved_shape(name, part, tmp):
    """The print pieces [part, tab, tab, ...] of the saved stage-5 file cad/<name>.FCStd,
    read from a copy of the file in tmp. Refuses a file or an open document of that name
    that is not up to date."""
    path = os.path.join(CAD_DIR, name + ".FCStd")
    assert os.path.isfile(path), "%s: not saved" % path
    opened = App.listDocuments().get(name)
    if opened is not None:
        assert os.path.normcase(os.path.normpath(opened.FileName)) == os.path.normcase(path), (
            "%s: the open document is not the file %s" % (name, path))
        if App.GuiUp:
            import FreeCADGui as Gui
            assert not Gui.getDocument(name).Modified, (
                "%s: the open document has unsaved changes, save or close it" % name)
        _check_stage5(opened, part, name + " (open document)")
    copy = os.path.join(tmp, name + "_export.FCStd")
    shutil.copyfile(path, copy)
    active = App.ActiveDocument.Name if App.ActiveDocument else None
    doc = App.openDocument(copy, hidden=True)
    try:
        _check_stage5(doc, part, name + " (saved file)")
        shp = shape(doc).copy()
        assert shp.isValid() and len(shp.Solids) == 1, "%s: body not one valid solid" % name
        tabs = []
        if part == "male":
            tabs = [t.copy() for t in doc.getObject("Tabs").Shape.Solids]
            assert tabs and all(t.isValid() for t in tabs), "%s: no valid tabs" % name
            assert all(t.distToShape(shp)[0] > 0.05 for t in tabs), "%s: a tab touches" % name
        if opened is not None:
            assert _same(_signature(opened), _signature(doc)), (
                "%s: the open document differs from the saved file, save or close it" % name)
    finally:
        App.closeDocument(doc.Name)
        if active in App.listDocuments():
            App.setActiveDocument(active)
    return [shp.Solids[0]] + tabs


def _write_stl(name, solids, path):
    """Mesh the pieces into one STL at path. Asserts that the mesh, and the file read back,
    is closed and manifold, with one component per piece and the size of the pieces."""
    import Mesh
    import MeshPart
    shp = Part.makeCompound(solids)
    bb = shp.BoundBox
    volume = sum(x.Volume for x in solids)
    mesh = MeshPart.meshFromShape(Shape=shp, LinearDeflection=LINEAR_DEFLECTION, Relative=False)
    mesh.write(path)
    back = Mesh.Mesh(path)
    for mm, what in ((mesh, "mesh"), (back, "file")):
        mb = mm.BoundBox
        assert mm.isSolid(), "%s %s: not closed" % (name, what)
        assert not mm.hasNonManifolds(), "%s %s: non-manifold" % (name, what)
        assert not mm.hasSelfIntersections(), "%s %s: self-intersections" % (name, what)
        assert mm.countComponents() == len(solids), (name, what, "pieces", mm.countComponents())
        got = (mb.XMin, mb.XMax, mb.YMin, mb.YMax, mb.ZMin, mb.ZMax)
        want = (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)
        assert all(abs(a - b) < 1e-3 for a, b in zip(got, want)), (name, what, got, want)
        assert abs(mm.Volume - volume) < 1e-3*volume, (name, what, "volume", mm.Volume)
    assert back.CountFacets == mesh.CountFacets, name
    print("stl %s: %d pieces, %d facets, bbox %.2f x %.2f x %.2f, volume %.1f mm3"
          % (name, len(solids), mesh.CountFacets, bb.XLength, bb.YLength, bb.ZLength,
             mesh.Volume))


def export(n=4, parts=("female",)):
    """Write stl/dupont_{n}v_{part}.stl from the saved stage-5 files, in the model
    orientation and position. The female is ready to print: its bed face is at Z 0. The male
    comes with its loose tabs, and turning it onto its -X face is a slicer step.

    The meshes are written and checked in a temporary folder first: the files in stl/ are
    replaced only when all the parts pass."""
    os.makedirs(STL_DIR, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="export_", dir=STL_DIR)
    try:
        ready = []
        for part in parts:
            name = "dupont_%dv_%s" % (n, part)
            new = os.path.join(tmp, name + ".stl")
            _write_stl(name, _saved_shape(name, part, tmp), new)
            ready.append((new, os.path.join(STL_DIR, name + ".stl")))
        for new, path in ready:
            os.replace(new, path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("EXPORT PASS")


def _save(doc):
    os.makedirs(CAD_DIR, exist_ok=True)
    doc.recompute()           # the checks call solve() on sketches; leave nothing touched
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    assert not bad, "%s: invalid objects before save: %s" % (doc.Name, bad)
    path = os.path.join(CAD_DIR, doc.Name + ".FCStd")
    doc.saveAs(path)
    if App.GuiUp:
        # A scripted save leaves the GUI "modified" mark on; export() reads that mark.
        import FreeCADGui as Gui
        Gui.getDocument(doc.Name).Modified = False
    print("saved", path)
