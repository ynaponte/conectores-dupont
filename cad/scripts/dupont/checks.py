"""Stage checks. f = female document, m = male document."""
import FreeCAD as App
import Part

from .lib import inside, shape, val, width_x, ymax, zmax

V = App.Vector

SKETCHES = {
    "female": ("S1_F_plan", "S1_F_front", "S1_F_tongue"),
    "male": ("S1_M_plan", "S1_M_front", "S1_M_tongue"),
}


def close(a, b):
    return abs(a - b) < 1e-3


def stage1(f, m):
    for doc, part in ((f, "female"), (m, "male")):
        for n in SKETCHES[part]:
            s = doc.getObject(n)
            assert s is not None, n
            assert s.solve() == 0 and s.FullyConstrained, "%s not fully constrained" % n
    # Expected sizes come from the primitive Params, not from the derived cells (an
    # override of clr_x etc. must still pass, and a wrong derived formula must fail).
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    # Female plan: -X wall face to the top of the thumb-pad ridges.
    blade_side = half_body + q("blade_gap") + q("blade_t")
    assert close(width_x(f, "S1_F_plan"), half_body + blade_side + q("pad_out") + q("ridge_h"))
    assert close(ymax(f, "S1_F_plan"), q("body_len") + q("relief_len_f"))
    # Male front: x_out_neg..x_out_pos (not symmetric), top at z_out_top.
    side = q("clr_mate") + q("sock_wall")
    assert close(width_x(m, "S1_M_front"), (half_body + side) + (blade_side + side))
    assert close(zmax(m, "S1_M_front"), h_body + q("key_h") + q("clr_mate") + q("key_cap"))


# Last blocking feature of each part. Its Shape is the Body at the end of stage 2.
BLOCKING_TIP = {"female": "B2_F_key_pad", "male": "B2_M_socket_pad"}


def blocking(doc, part):
    """Body shape at the end of stage 2 (later stages change the bbox)."""
    tip = doc.getObject(BLOCKING_TIP[part])
    assert tip is not None, BLOCKING_TIP[part]
    return tip.Shape


def bbox_is(shp, x0, x1, y0, y1, z0, z1):
    b = shp.BoundBox
    got = (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)
    want = (x0, x1, y0, y1, z0, z1)
    assert all(close(a, w) for a, w in zip(got, want)), "bbox %s != %s" % (
        [round(a, 3) for a in got], [round(w, 3) for w in want])


def stage2(f, m):
    bf, bm = blocking(f, "female"), blocking(m, "male")
    for doc, tip in ((f, bf), (m, bm)):
        for shp in (tip, shape(doc)):
            assert shp.isValid() and len(shp.Solids) == 1, "%s: not one valid solid" % doc.Name
        for s in doc.Objects:
            if s.Name.startswith("B2_") and s.TypeId == "Sketcher::SketchObject":
                assert s.solve() == 0 and s.FullyConstrained, "%s not fully constrained" % s.Name
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_in = half_body + q("blade_gap")
    x_blade_out = x_blade_in + q("blade_t")
    side = q("clr_mate") + q("sock_wall")
    x_out_neg = -(half_body + side)
    # No ridges and no hook yet: the thumb pad face is the +X end.
    bbox_is(bf, -half_body, x_blade_out + q("pad_out"),
            0, q("body_len") + q("relief_len_f"), 0, h_body + q("key_h"))
    bbox_is(bm, x_out_neg, x_blade_out + side,
            -(q("body_len") + q("relief_len")), q("sock_depth"),
            -q("clr_mate") - q("sock_floor"), h_body + q("key_h") + q("clr_mate") + q("key_cap"))
    # Male rear: the -X face is at x_out_neg, the +X face at W_body/2.
    sec = Part.Compound(bm.slice(V(0, 1, 0), -10.0)).BoundBox
    assert close(sec.XMin, x_out_neg) and close(sec.XMax, half_body), (sec.XMin, sec.XMax)
    # The female blade is a separate prong: the slot is empty from the root block to the
    # guard, and the blade end is free of the guard.
    for x0, x1, y0, y1 in ((half_body, x_blade_in, q("root_len"), q("guard_y0")),
                           (half_body, x_blade_out, q("blade_end"), q("guard_y0"))):
        gap = Part.makeBox(x1 - x0, y1 - y0, h_body, V(x0, y0, 0))
        assert bf.common(gap).Volume < 1e-6, ("slot not empty", x0, x1, y0, y1)
    zm = h_body/2
    for name, p in (
        ("root block", V(half_body + q("blade_gap")/2, q("root_len")/2, zm)),
        ("blade", V(x_blade_out - q("blade_t")/2, 8.0, zm)),
        ("thumb pad", V(x_blade_out + q("pad_out")/2, 16.5, zm)),
        ("guard", V(x_blade_in, q("guard_y0") + q("guard_t")/2, zm)),
        ("key step", V((q("key_x") + half_body)/2, q("sock_depth")/2, h_body + q("key_h")/2)),
    ):
        assert inside(bf, p), name


STAGES = {1: stage1, 2: stage2}
