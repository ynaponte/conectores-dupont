"""FreeCAD helpers for the DuPont housing scripts."""
import re

import FreeCAD as App
import Part
import Sketcher

from .params import ALIAS, DERIVED, PARAMS

SHEET = "Params"
# An identifier not after "." and not a function call ("max(") is an alias.
_IDENT = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\b(?!\s*\()")


def alias(name):
    """Spreadsheet alias of a plan parameter name."""
    return ALIAS.get(name, name)


def new_doc(name):
    """Close a document with this name, then create it."""
    if name in App.listDocuments():
        App.closeDocument(name)
    doc = App.newDocument(name)
    assert doc.Name == name, (doc.Name, name)
    return doc


def params_sheet(doc, overrides=None):
    """Create the Params spreadsheet from PARAMS and DERIVED."""
    values = dict(PARAMS)
    for k, v in (overrides or {}).items():
        assert k in values, "unknown parameter: %s" % k
        values[k] = v
    sh = doc.addObject("Spreadsheet::Sheet", SHEET)
    row = 1
    for k, v in values.items():
        sh.set("A%d" % row, k)
        sh.set("B%d" % row, repr(float(v)))
        sh.setAlias("B%d" % row, alias(k))
        row += 1
    for k, formula in DERIVED:
        sh.set("A%d" % row, k)
        sh.set("B%d" % row, "=" + formula)
        sh.setAlias("B%d" % row, alias(k))
        row += 1
    doc.recompute()
    return sh


def sheet_expr(expr):
    """Turn an alias expression ("-W_body/2") into a document expression."""
    return _IDENT.sub(lambda m: "%s.%s" % (SHEET, alias(m.group(1))), expr)


def evaluate(doc, expr):
    return float(doc.getObject(SHEET).evalExpression(sheet_expr(expr)))


def val(doc, name):
    return float(doc.getObject(SHEET).get(alias(name)))


def plane(body, role):
    for f in body.Origin.OriginFeatures:
        if f.Role == role:
            return f
    raise KeyError(role)


def poly_sketch(body, name, plane_role, loops, construction=None):
    """Sketch of closed polygon loops. Each vertex is two alias expressions.

    Each vertex is constrained from the origin (DistanceX / DistanceY bound to
    the spreadsheet). A literal "0" uses point-on-axis instead.
    """
    doc = body.Document
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(plane(body, plane_role), "")]
    sk.MapMode = "FlatFace"
    groups = [(lp, False) for lp in loops] + [(lp, True) for lp in (construction or [])]
    for loop, cons in groups:
        pts = [App.Vector(evaluate(doc, x), evaluate(doc, y), 0) for x, y in loop]
        n = len(pts)
        first = None
        for i in range(n):
            g = sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % n]), cons)
            if first is None:
                first = g
            else:
                sk.addConstraint(Sketcher.Constraint("Coincident", g - 1, 2, g, 1))
            x, y = loop[i]
            if x.strip() == "0":
                sk.addConstraint(Sketcher.Constraint("PointOnObject", g, 1, -2))
            else:
                c = sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, g, 1, pts[i].x))
                sk.setExpression("Constraints[%d]" % c, sheet_expr(x))
            if y.strip() == "0":
                sk.addConstraint(Sketcher.Constraint("PointOnObject", g, 1, -1))
            else:
                c = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, g, 1, pts[i].y))
                sk.setExpression("Constraints[%d]" % c, sheet_expr(y))
        sk.addConstraint(Sketcher.Constraint("Coincident", first + n - 1, 2, first, 1))
    doc.recompute()
    return sk


def _check_feature(feat):
    """Assert that a PartDesign feature recomputed to one valid solid."""
    name = feat.Name
    bad = [s for s in feat.State if s in ("Invalid", "Error", "Touched")]
    assert not bad, "%s: recompute failed, State=%s" % (name, list(feat.State))
    assert feat.isValid(), "%s: invalid feature" % name
    shp = feat.Shape
    assert not shp.isNull(), "%s: null shape" % name
    assert shp.isValid(), "%s: invalid shape" % name
    assert len(shp.Solids) == 1, "%s: %d solids" % (name, len(shp.Solids))


def _extrude(body, type_id, name, sketch, length, symmetric, reverse):
    doc = body.Document
    p = body.newObject(type_id, name)
    p.Profile = sketch
    p.Length = evaluate(doc, length)
    p.setExpression("Length", sheet_expr(length))
    if symmetric:
        p.SideType = "Symmetric"
    p.Reversed = reverse
    sketch.Visibility = False
    doc.recompute()
    _check_feature(p)
    return p


def pad(body, name, sketch, length, symmetric=False, reverse=False):
    """PartDesign Pad of a sketch. length is an alias expression.

    symmetric: the pad goes length/2 to each side of the sketch plane
    (total length = length).
    """
    return _extrude(body, "PartDesign::Pad", name, sketch, length, symmetric, reverse)


def pocket(body, name, sketch, length, symmetric=False, reverse=False):
    """PartDesign Pocket of a sketch. length is an alias expression.

    Without reverse, a pocket cuts against the sketch normal.
    symmetric: length/2 to each side of the sketch plane (total = length).
    """
    return _extrude(body, "PartDesign::Pocket", name, sketch, length, symmetric, reverse)


def global_bbox(feat):
    """Global bounding box of the volume that a pad or pocket adds or removes."""
    s = feat.AddSubShape.copy()
    s.Placement = feat.getGlobalPlacement().multiply(s.Placement)
    return s.BoundBox


def hide_sketches(doc):
    """Show the solid Body only (sketches hidden)."""
    for o in doc.Objects:
        if o.TypeId.startswith("Sketcher::"):
            o.Visibility = False
    doc.getObject("Body").Visibility = True


def rect(x0, x1, y0, y1):
    """Rectangle loop from alias expressions."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _activate_window(doc_name):
    import FreeCADGui as Gui
    from PySide import QtWidgets
    area = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
    for w in area.subWindowList():
        if w.windowTitle().startswith(doc_name + " : "):
            area.setActiveSubWindow(w)
            break
    App.setActiveDocument(doc_name)


def show(doc, name):
    """GUI only: open one sketch for a review screenshot.

    The sketch opens in edit mode (construction lines visible) and the
    view switches to the empty constraint virtual space (no dimension labels).
    Then take the view with get_view(..., focus_object=name).
    """
    import FreeCADGui as Gui
    gd = Gui.getDocument(doc.Name)
    _activate_window(doc.Name)
    if gd.getInEdit() is not None:
        gd.resetEdit()
    for o in doc.Objects:
        if o.TypeId.startswith("Sketcher::"):
            o.Visibility = False
    gd.setEdit(name)
    Gui.runCommand("Sketcher_SwitchVirtualSpace")


def shape(doc):
    return doc.getObject("Body").Shape


def inside(shp, v):
    return shp.isInside(v, 1e-6, True)


def edges(doc, sketch):
    """Non-construction edges of a sketch, in global coordinates."""
    sk = doc.getObject(sketch) if isinstance(sketch, str) else sketch
    pl = sk.getGlobalPlacement()
    out = []
    for i, g in enumerate(sk.Geometry):
        if sk.getConstruction(i):
            continue
        e = g.toShape()
        e.Placement = pl
        out.append(e)
    return out


def _bbox(doc, sketch):
    return Part.Compound(edges(doc, sketch)).BoundBox


def width_x(doc, sketch):
    return _bbox(doc, sketch).XLength


def zmax(doc, sketch):
    return _bbox(doc, sketch).ZMax


def ymin(doc, sketch):
    return _bbox(doc, sketch).YMin


def ymax(doc, sketch):
    return _bbox(doc, sketch).YMax
