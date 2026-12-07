"""Stage checks. f = female document, m = male document."""
import math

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
            if s.Name.startswith(("B2_", "C3_")) and s.TypeId == "Sketcher::SketchObject":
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
    assert close(sec.ZMax, h_body), ("male rear top", sec.ZMax)
    # The key step is on the blade side only: nothing above the roof at X < key_x.
    _empty(bf, _box(-half_body, q("key_x"), 0, q("body_len") + q("relief_len_f"),
                    h_body, h_body + q("key_h")), "female roof at X < key_x")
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


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _empty(s, box, what):
    v = s.common(box).Volume
    assert v < 1e-6, "%s not empty: %.6f" % (what, v)


def _full(s, box, what):
    v, full = s.common(box).Volume, box.Volume
    assert abs(v - full) < 1e-4, "%s not solid: %.6f of %.6f" % (what, v, full)


def housings(doc, sign, dy=0.0, dz=0.0):
    """N housing boxes (house_w x house_l x house_h) seated on the lip, floor at Z floor_t.

    sign: +1 female (cavity at +Y), -1 male (cavity at -Y).
    dy: moves a box away from the lip (dy < 0 goes into the lip). dz: moves a box up.
    """
    N, p = val(doc, "N"), val(doc, "pitch")
    w, l, h = val(doc, "house_w"), val(doc, "house_l"), val(doc, "house_h")
    y_near = val(doc, "lip_t") + dy                 # distance of the front end from Y = 0
    y0 = y_near if sign > 0 else -(y_near + l)      # box YMin
    z0 = val(doc, "floor_t") + dz
    out = []
    for i in range(int(round(N))):
        xc = (i - (N - 1) / 2.0) * p
        out.append(Part.makeBox(w, l, h, V(xc - w / 2.0, y0, z0)))
    return out


def _rigid(f):
    """The female without the flexible blade and what hangs on it."""
    q = lambda a: val(f, a)
    return shape(f).cut(_box(q("W_body")/2 + 0.001, 20, q("root_len"), 30, -2, 8))


def polarized(f, m):
    """The female turned 180 degrees about Y cannot go 3 mm into the socket, at any
    sideways or height shift."""
    q = lambda a: val(f, a)
    rigid = _rigid(f)                   # no flexible blade
    flip = rigid.copy(); flip.rotate(V(0, 0, q("H_body")/2), V(0, 1, 0), 180)
    sock = shape(m).common(_box(-20, 20, 0, q("sock_depth"), -5, 12))
    for i in range(-20, 21):            # sideways shift, 0.25 steps
        for j in range(-10, 11):        # height shift, 0.1 steps
            p = flip.copy(); p.translate(V(i*0.25, q("sock_depth") - 3.0, j*0.1))
            v = p.common(sock).Volume
            assert v > 0.5, ("flipped plug enters", i*0.25, j*0.1, v)


def floating_lines(s, support=()):
    """Corners that start in mid-air when the part is printed rolled 45 degrees about Y
    (-X and -Z down), read from the unrotated shape.

    Edges parallel to Y are sampled each 0.1 mm. A sample is a start point when the
    material is straight above it and both sides at its height are empty. Points on the
    bed (lowest x+z) and inside a support box (App.BoundBox) are ignored.
    Returns [(x, z, y_start, y_end)] for the runs longer than 3.0 mm.
    """
    step, e = 0.1, 0.02
    bed = min(v.X + v.Z for v in s.Vertexes)
    found = {}                          # (x, z) -> set of k; sample k is at Y (k + 0.5)*step
    for edge in s.Edges:
        b = edge.BoundBox
        if b.XLength > 1e-6 or b.ZLength > 1e-6 or b.YLength < 1e-6:
            continue                    # not parallel to Y
        x, z = b.XMin, b.ZMin
        if x + z < bed + 1e-3:
            continue
        for k in range(int(math.floor(b.YMin/step)) - 1, int(math.ceil(b.YMax/step)) + 1):
            y = (k + 0.5)*step
            if not b.YMin + 1e-6 < y < b.YMax - 1e-6:
                continue
            p = V(x, y, z)
            if any(box.isInside(p) for box in support):
                continue
            if (inside(s, p + V(e, 0, e)) and not inside(s, p + V(-e, 0, e))
                    and not inside(s, p + V(e, 0, -e))):
                found.setdefault((round(x, 3), round(z, 3)), set()).add(k)
    out = []
    for (x, z), ks in sorted(found.items()):
        ks = sorted(ks)
        first = 0
        for i in range(len(ks)):
            if i + 1 == len(ks) or ks[i + 1] != ks[i] + 1:
                if (ks[i] - ks[first] + 1)*step > 3.0 + 1e-9:
                    out.append((x, z, round(ks[first]*step, 3), round((ks[i] + 1)*step, 3)))
                first = i + 1
    return out


def support_boxes(d, sg):
    """Where slicer support is accepted: the +X relief walls (X > 0, |Y| > body_len) and,
    on the female, the latch slot (X > W_body/2, Y 0..guard end). sg = +1 female, -1 male."""
    q = lambda a: val(d, a)
    big, eps = 1000.0, 1e-6
    box = lambda x0, x1, y0, y1: App.BoundBox(x0, y0, -big, x1, y1, big)
    bl = q("body_len")
    if sg < 0:
        return [box(eps, big, -big, -bl - eps)]
    return [box(q("W_body")/2 + eps, big, 0, q("guard_y0") + q("guard_t")),
            box(eps, big, bl + eps, big)]


def floating_check(f, m, sf, sm):
    """Print floating_lines of both parts. Positive controls without support boxes, then
    the places of the male that must report nothing."""
    q = lambda a: val(f, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    x_out_neg = -(half_body + q("clr_mate") + q("sock_wall"))
    raw, rest = {}, {}
    for part, d, s, sg in (("female", f, sf, 1), ("male", m, sm, -1)):
        raw[part] = floating_lines(s)
        rest[part] = floating_lines(s, support_boxes(d, sg))
        print(part, "floating_lines (x, z, y_start, y_end), no support:", raw[part])
        print(part, "floating_lines, with support boxes:", rest[part])
    # The female blade starts in the air, from the root fillet to its end.
    x_in = half_body + q("blade_gap")
    assert any(close(x, x_in) and close(z, 0) and y0 <= q("root_len") + q("root_fillet") + 0.1
               and y1 >= q("blade_end") - 0.1 for x, z, y0, y1 in raw["female"]), \
        "floating_lines misses the female blade"
    assert not [l for l in rest["male"] if close(l[0], x_out_neg)], "male -X rear edge floats"
    if m.getObject("L4_M_slits_pocket") is None:        # tongue lines come with the slits
        # The male +X relief wall starts in the air (it needs the support box) ...
        rear = -(q("body_len") + q("relief_len"))
        assert any(close(x, half_cav) and close(z, 0) and close(y0, rear)
                   for x, z, y0, y1 in raw["male"]), "floating_lines misses the male relief wall"
        # ... and nothing else under the +X wall does.
        under = [l for l in rest["male"]
                 if half_cav - 1e-3 <= l[0] <= half_body + 1e-3 and l[1] <= 1e-3]
        assert not under, ("male +X wall floats", under)


def cavity_features(f, m, sf, sm):
    """Relief gaps, female +X wall step, male recess and stepped socket (expected values
    from the primitive Params)."""
    q = lambda a: val(f, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    cm, depth, bl = q("clr_mate"), q("sock_depth"), q("body_len")
    z_bot = -cm - q("sock_floor")
    rear_f, rear_m = bl + q("relief_len_f"), bl + q("relief_len")
    _empty(sf, _box(-half_cav, half_cav, bl, rear_f, 0, h_body), "female relief gap")
    _empty(sm, _box(-half_cav, half_cav, -rear_m, -bl, z_bot, h_body), "male relief gap")
    # +X wall step: full height, but the guard stays joined to the wall.
    x_step = half_body - q("wall_step")
    gy0, gy1 = q("guard_y0"), q("guard_y0") + q("guard_t")
    for y0, y1 in ((q("wall_step_y"), gy0), (gy1, rear_f)):
        _empty(sf, _box(x_step, half_body, y0, y1, 0, h_body), "+X wall step Y %.1f" % y0)
    _full(sf, _box(x_step, half_body, gy0, gy1, 0, h_body), "guard junction")
    assert inside(sf, V((half_cav + x_step)/2, rear_f - 0.5, h_body/2)), "+X relief wall"
    assert inside(sf, V(half_body - q("wall_step")/2, q("wall_step_y") - 0.5, h_body/2)), \
        "+X wall before the step"
    # Male recess under the tongues, open to the +X face (no skirt on +X).
    yr = q("lip_t") + q("house_l") + q("clr_axial") - q("tongue_len")
    _empty(sm, _box(-half_cav, half_body, -rear_m, -yr, z_bot, 0), "male recess")
    _full(sm, _box(-(half_body + cm + q("sock_wall")), -half_cav, -bl, 0, z_bot, 0), "-X skirt")
    assert inside(sm, V(0, -yr + 0.3, z_bot/2)), "male floor block in front of the recess"
    # Socket: stepped inner profile, higher on the blade side.
    x_neg = -(half_body + cm)
    x_pos = half_body + q("blade_gap") + q("blade_t") + cm
    x_key = q("key_x") - cm
    z_top, z_key = h_body + cm, h_body + q("key_h") + cm
    _empty(sm, _box(x_neg, x_pos, 0, depth, -cm, z_top), "socket")
    _empty(sm, _box(x_key, x_pos, 0, depth, z_top, z_key), "socket key room")
    _full(sm, _box(x_neg, x_key, 0, depth, z_top, z_key), "low socket roof")


def stage3(f, m):
    sf, sm = shape(f), shape(m)
    for s in (sf, sm):
        assert s.isValid() and len(s.Solids) == 1
    assert sf.common(sm).Volume < 1e-6, ("mated interference", sf.common(sm).Volume)
    rigid = _rigid(f)
    for k in range(15):                             # pulling out the correct female
        p = rigid.copy(); p.translate(V(0, k, 0))
        v = p.common(sm).Volume
        assert v < 1e-6, ("female blocked at +Y", k, v)
    for d, s, sg in ((f, sf, 1), (m, sm, -1)):
        for h in housings(d, sg):
            assert s.common(h).Volume < 1e-6, ("housing does not fit", sg)
        for h in housings(d, sg, dy=-0.3):          # into the lip
            assert s.common(h).Volume > 0.01, ("no lip", sg)
    for pin in (5.5, 6.0, 6.5):                     # Review Focus 5
        lip, ax = val(f, "lip_t"), val(f, "clr_axial")
        assert pin - lip <= val(m, "sock_depth") - 3.0
        assert pin - 2*lip - 3*ax >= 3.0
    cavity_features(f, m, sf, sm)
    floating_check(f, m, sf, sm)
    polarized(f, m)                                 # Review Focus 1 and 2


STAGES = {1: stage1, 2: stage2, 3: stage3}
