"""Stage checks. f = female document, m = male document."""
import bisect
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
            if s.Name.startswith(("B2_", "C3_", "L4_", "D5_")) and s.TypeId == "Sketcher::SketchObject":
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


class _ProbeLine:
    """inside() for points of one line parallel to Y, without one solid classification per
    point (Shape.isInside builds a classifier over all faces each time).

    The places where the line meets the boundary of the solid (section; the ends of the
    overlap where the line lies in a face) split it into segments of one state. A segment
    is classified once, with inside() at its middle, when a point in it is asked for. A
    point within 1e-6 of a split gets its own inside() call.
    """

    def __init__(self, s, x, z, lo, hi):
        self.s, self.x, self.z = s, x, z
        cut = Part.makeLine(V(x, lo, z), V(x, hi, z)).section(s)
        self.ys = sorted({lo, hi} | {v.Y for v in cut.Vertexes})
        self.known = {}

    def inside(self, y):
        ys = self.ys
        i = bisect.bisect_left(ys, y)
        if not 0 < i < len(ys) or min(y - ys[i - 1], ys[i] - y) <= 1e-6:
            return inside(self.s, V(self.x, y, self.z))
        if i not in self.known:
            self.known[i] = inside(self.s, V(self.x, (ys[i - 1] + ys[i])/2, self.z))
        return self.known[i]


STEP, PHASE = 0.1, 0.037        # sample k of an edge is at Y k*STEP + PHASE


def floating_starts(s, support=()):
    """The samples [(x, y, z, k)] that start in mid-air (see floating_lines)."""
    e = 0.02
    LEDGE = 0.2
    bed = min(v.X + v.Z for v in s.Vertexes)
    lo, hi = s.BoundBox.YMin - 1.0, s.BoundBox.YMax + 1.0
    lines = {}                          # (x, z) of a probe line -> _ProbeLine

    def probe(x, y, z):
        key = (round(x, 6), round(z, 6))
        if key not in lines:
            lines[key] = _ProbeLine(s, x, z, lo, hi)
        return lines[key].inside(y)

    starts = []
    for edge in s.Edges:
        b = edge.BoundBox
        if b.XLength > 1e-6 or b.ZLength > 1e-6 or b.YLength < 1e-6:
            continue                    # not parallel to Y
        x, z = b.XMin, b.ZMin
        if x + z < bed + 1e-3:
            continue
        for k in range(int(math.floor(b.YMin/STEP)) - 1, int(math.ceil(b.YMax/STEP)) + 1):
            y = k*STEP + PHASE
            if not b.YMin + 1e-6 < y < b.YMax - 1e-6:
                continue
            if any(box.isInside(V(x, y, z)) for box in support):
                continue
            if (probe(x + e, y, z + e) and not probe(x - e, y, z + e)
                    and not probe(x + e, y, z - e)
                    and not probe(x + LEDGE, y, z - LEDGE)):
                starts.append((x, y, z, k))
    return starts


def floating_lines(s, support=(), starts=None):
    """Corners that start in mid-air when the part is printed rolled 45 degrees about Y
    (-X and -Z down), read from the unrotated shape.

    Edges parallel to Y are sampled each 0.1 mm. A sample is a start point when the
    material is straight above it and both sides at its height are empty. Points on the
    bed (lowest x+z) and inside a support box (App.BoundBox) are ignored. So is a corner
    with material at p+(LEDGE, 0, -LEDGE): the accepted 0.15 mm ledge where the outer +X
    tongue slit passes W_cav/2.
    The samples are off the 0.05 mm grid: an edge split at a sample point would cut one
    run into two short ones.
    starts: floating_starts(s) already computed for this shape (the support boxes then
    only filter it).
    Returns [(x, z, y_start, y_end)] for the runs longer than 3.0 mm.
    """
    if starts is None:
        starts = floating_starts(s, support)
    found = {}                          # (x, z) -> set of k
    for x, y, z, k in starts:
        if not any(box.isInside(V(x, y, z)) for box in support):
            found.setdefault((round(x, 3), round(z, 3)), set()).add(k)
    out = []
    for (x, z), ks in sorted(found.items()):
        ks = sorted(ks)
        first = 0
        for i in range(len(ks)):
            if i + 1 == len(ks) or ks[i + 1] != ks[i] + 1:
                if (ks[i] - ks[first] + 1)*STEP > 3.0 + 1e-9:
                    out.append((x, z, round(ks[first]*STEP, 3), round((ks[i] + 1)*STEP, 3)))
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
        starts = floating_starts(s)                 # one probe run for both lists
        raw[part] = floating_lines(s, starts=starts)
        rest[part] = floating_lines(s, support_boxes(d, sg), starts=starts)
        print(part, "floating_lines (x, z, y_start, y_end), no support:", raw[part])
        print(part, "floating_lines, with support boxes:", rest[part])
    # The female blade starts in the air, from the root fillet to its end.
    x_in = half_body + q("blade_gap")
    assert any(close(x, x_in) and close(z, 0) and y0 <= q("root_len") + q("root_fillet") + 0.1
               and y1 >= q("blade_end") - 0.1 for x, z, y0, y1 in raw["female"]), \
        "floating_lines misses the female blade"
    assert not [l for l in rest["male"] if close(l[0], x_out_neg)], "male -X rear edge floats"
    if m.getObject("L4_M_slits_pocket") is None:        # later: see detail_checks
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


def tongues_free(d, s, sg):
    """Each tongue is a free beam, held only at its root (values from Params, not sketches).

    sg: +1 female (tongues at +Y), -1 male (tongues at -Y).
    """
    q = lambda a: val(d, a)
    N, pitch, tw = int(round(q("N"))), q("pitch"), q("tongue_w")
    sw, hw = pitch - tw, (N*pitch + q("clr_x"))/2
    fl, hh = q("floor_t"), q("tongue_hook_h")
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    yr, ye = yc - q("tongue_len"), yc + q("tongue_tail")
    ys = lambda a, b: (min(sg*a, sg*b), max(sg*a, sg*b))   # Y range at the part side
    part = "female" if sg > 0 else "male"
    for k in range(N + 1):                                 # slits: open over the full tongue length
        xc = (k - N/2.0)*pitch
        _empty(s, _box(xc - sw/2, xc + sw/2, *ys(yr, ye), 0, fl), "%s slit %d" % (part, k))
        # Hook band: no material joins two hooks, or an outer hook to the cavity wall.
        x0, x1 = max(xc - sw/2, -hw), min(xc + sw/2, hw)
        _empty(s, _box(x0, x1, *ys(yr, ye), fl, fl + hh), "%s hook gap %d" % (part, k))
    # Floor removed behind the tongue ends.
    _empty(s, _box(-hw, hw, *ys(ye, q("body_len")), 0, fl), "%s floor behind tongues" % part)
    if sg < 0:                                             # male: recess under the tongues
        _empty(s, _box(-hw, hw, *ys(yr, q("body_len")), -q("clr_mate") - q("sock_floor"), 0),
               "male recess under the tongues")
    nl, nh, hf = q("nail_l"), q("nail_h"), q("tongue_hook_flat")
    for i in range(N):
        xc = (i - (N - 1)/2.0)*pitch
        tag = "%s tongue %d" % (part, i)
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yr, ye - nl), 0, fl), tag)
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yc, yc + hf), fl, fl + hh), tag + " hook")
        _empty(s, _box(xc - tw/2, xc + tw/2, *ys(ye - nl, ye), 0, nh), tag + " nail step")
        assert inside(s, V(xc, sg*(yr - 0.1), fl/2)), tag + " root"                    # attached


def raked_catch(d, s, sg):
    """The tongue catch face leans tongue_rake: its top is d = tongue_hook_h*tan(rake) nearer
    the housing than its foot. d is computed here in Python, not read from the sheet."""
    q = lambda a: val(d, a)
    N, pitch = int(round(q("N"))), q("pitch")
    fl, hh = q("floor_t"), q("tongue_hook_h")
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    dd = hh*math.tan(math.radians(q("tongue_rake")))
    assert close(dd, q("tongue_rake_d")), (dd, q("tongue_rake_d"))
    part = "female" if sg > 0 else "male"
    for i in range(N):
        xc = (i - (N - 1)/2.0)*pitch
        tag = "%s tongue %d catch" % (part, i)
        top, foot = fl + hh - 0.05, fl + 0.05
        # Near the top, the face overhangs toward the housing: material at yc - d/2 ...
        assert inside(s, V(xc, sg*(yc - dd/2), top)), tag + ": no lean at the top"
        # ... but at the foot the same Y is in front of the face (void under the overhang).
        assert not inside(s, V(xc, sg*(yc - dd/2), foot)), tag + ": material at the foot"
        # Nothing beyond the face top.
        assert not inside(s, V(xc, sg*(yc - dd - 0.02), top)), tag + ": material beyond the face"


def tongue_checks(d, s, sg):
    """The V1 tongue assertions for one part: free beams, raked catch, hook ramp, a seated
    housing (on the floor and against the roof) is free, a pulled housing is held."""
    q = lambda a: val(d, a)
    part = "female" if sg > 0 else "male"
    tongues_free(d, s, sg)
    raked_catch(d, s, sg)
    for dz in (0.0, q("clr_z")):
        for i, h in enumerate(housings(d, sg, dz=dz)):
            v = s.common(h).Volume
            assert v < 1e-6, "%s: seated housing %d dz=%.2f interferes: %.6f" % (part, i, dz, v)
        for i, h in enumerate(housings(d, sg, dy=0.6, dz=dz)):
            v = s.common(h).Volume
            assert v > 0.01, "%s: housing %d dz=%.2f pulled 0.6 is not held: %.6f" % (part, i, dz, v)
    # Hook ramp: probes 0.05 on each side of the slope of tongue 0.
    fl, hh, ramp = q("floor_t"), q("tongue_hook_h"), q("tongue_ramp")
    y0 = q("lip_t") + q("house_l") + q("clr_axial") + q("tongue_hook_flat")
    xc = -(q("N") - 1)/2.0*q("pitch")
    length = math.hypot(ramp, hh)
    ny, nz = hh/length, ramp/length                 # outward normal (female frame)
    ym, zm = y0 + ramp/2, fl + hh/2
    assert inside(s, V(xc, sg*(ym - 0.05*ny), zm - 0.05*nz)), part + ": no material under the ramp"
    assert not inside(s, V(xc, sg*(ym + 0.05*ny), zm + 0.05*nz)), part + ": material above the ramp"
    # Engagement, strain and room for the wire.
    assert hh - q("clr_z") >= 0.35 - 1e-9
    assert 1.5*fl*(hh + 0.1)/q("tongue_len")**2 <= 0.020
    assert hh <= (q("house_h") - q("wire_od"))/2 + 1e-9


def latch_release(f, sf):
    """Review Focus 3: the thumb releases the latch. The tail slot is empty, and the blade,
    as an end-loaded cantilever from Y root_len loaded at the pad middle, deflected by
    (hook overlap + 0.1) at the catch, stays inside the gap behind it."""
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_out = half_body + q("blade_gap") + q("blade_t")
    _empty(sf, _box(half_body - q("wall_step"), half_body, q("wall_step_y"), q("blade_end"),
                    0, h_body), "tail slot")
    root = q("root_len")
    overlap = x_blade_out + q("hook_h") - (x_blade_out + q("clr_mate"))
    delta = overlap + 0.1
    a = q("hook_dist")                              # root to the catch face
    load_y = (q("pad_y0") + q("blade_end"))/2
    L = load_y - root

    def shape_fn(x):                                # P/(6 EI) = 1
        return x*x*(3*L - x) if x <= L else L*L*(3*x - L)

    def defl(y):
        return delta*shape_fn(y - root)/shape_fn(a)

    def gap(y):
        return q("blade_gap") + (q("wall_step") if y > q("wall_step_y") + 1e-9 else 0.0)

    ys = [root + i*(q("blade_end") - root)/500 for i in range(501)] + [q("wall_step_y")]
    worst = min(ys, key=lambda y: gap(y) - defl(y))
    for y in (q("y_catch") - q("hook_flat"), q("y_catch"), q("wall_step_y"), load_y, q("blade_end")):
        print("release: Y %.2f deflection %.3f, gap %.2f" % (y, defl(y), gap(y)))
    print("release: delta at catch %.3f, load at Y %.2f, smallest margin %.3f at Y %.2f"
          % (delta, load_y, gap(worst) - defl(worst), worst))
    assert gap(worst) - defl(worst) > 0, ("blade does not reach release", worst, defl(worst))
    # The whole hook flat leaves the window (its front end moves least).
    front = defl(q("y_catch") - q("hook_flat"))
    assert front >= overlap, ("hook flat front stays in the window", front, overlap)
    # Root strain for this load case (the load is at the pad, not at the hook).
    strain = 3*q("blade_t")*delta*L/shape_fn(a)
    print("release: root strain with the load at the pad %.4f" % strain)
    assert strain <= 0.020


def latch_features(f, m, sf, sm):
    """Root fillet, hook and ridges are there; the window has wall around it."""
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_in = half_body + q("blade_gap")
    x_out = x_in + q("blade_t")
    x_sock = x_out + q("clr_mate")
    y_catch = q("root_len") + q("hook_dist")
    zm = h_body/2
    # Concave root fillet in the slot corner (x_blade_in, root_len).
    r, yr, u = q("root_fillet"), q("root_len"), 2**-0.5
    xc, yc = x_in - r, yr + r
    for z in (0.05, zm, h_body - 0.05):
        assert inside(sf, V(x_in - 0.05, yr + 0.05, z)), "root fillet: corner"
        assert inside(sf, V(xc + (r + 0.05)*u, yc - (r + 0.05)*u, z)), "root fillet: outside arc"
        assert not inside(sf, V(xc + (r - 0.05)*u, yc - (r - 0.05)*u, z)), "root fillet: inside arc"
    # Hook: flat of height hook_h, inset in Z, ramp in front, nothing behind the catch.
    tip, mid = x_out + q("hook_h"), y_catch - q("hook_flat")/2
    z0, z1 = q("hook_inset"), h_body - q("hook_inset")
    _full(sf, _box(x_out, tip, y_catch - q("hook_flat"), y_catch, z0, z1), "hook flat")
    _empty(sf, _box(x_out, tip, y_catch, q("pad_y0"), 0, h_body), "behind the catch face")
    for lo, hi in ((0, z0), (z1, h_body)):
        _empty(sf, _box(x_out, tip, yr, q("pad_y0"), lo, hi), "hook Z inset")
    y_ramp = y_catch - q("hook_flat") - q("hook_ramp")
    _empty(sf, _box(x_out, tip, yr, y_ramp, 0, h_body), "before the ramp")
    ya = y_ramp + q("hook_ramp")/2
    assert inside(sf, V(x_out + q("hook_h")/2 - 0.05, ya + 0.05, zm)), "hook ramp: under"
    assert not inside(sf, V(x_out + q("hook_h")/2 + 0.05, ya - 0.05, zm)), "hook ramp: over"
    assert not inside(sf, V(tip + 0.05, mid, zm)), "hook too high"
    # Two thumb ridges, full height, with a gap between them.
    face = x_out + q("pad_out")
    for k in (0, 1):
        y0 = q("ridge_y") + k*q("ridge_step")
        _full(sf, _box(face, face + q("ridge_h"), y0, y0 + q("ridge_w"), 0, h_body), "ridge %d" % k)
    gap_y = q("ridge_y") + q("ridge_w") + 0.01
    _empty(sf, _box(face, face + q("ridge_h"), gap_y, q("ridge_y") + q("ridge_step") - 0.01,
                    0, h_body), "between the ridges")
    # Window: wall in front of it, behind it, above and below.
    x_wall = x_sock + q("sock_wall")
    win_clr_z = q("clr_mate") + 0.25
    wz0, wz1 = z0 - win_clr_z, z1 + win_clr_z
    wy0, wy1 = q("win_front"), y_catch + q("clr_axial")
    _full(sm, _box(x_sock, x_wall, wy1, q("sock_depth"), wz0, wz1), "wall behind the window")
    _full(sm, _box(x_sock, x_wall, 0, wy0, wz0, wz1), "wall before the window")
    _full(sm, _box(x_sock, x_wall, wy0, wy1, 0, wz0), "wall under the window")
    _full(sm, _box(x_sock, x_wall, wy0, wy1, wz1, h_body), "wall over the window")
    # The female has +/-clr_mate of free play in Z inside the socket. At both ends of it
    # the hook box keeps WIN_TOL above and below, for print tolerance.
    WIN_TOL = 0.2
    for dz in (-q("clr_mate"), q("clr_mate")):
        _empty(sm, _box(x_out, tip, y_ramp, y_catch, z0 + dz - WIN_TOL, z1 + dz + WIN_TOL),
               "window room around the hook, female shifted %+.2f in Z" % dz)


def stage4(f, m):
    sf, sm = shape(f), shape(m)
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_in = half_body + q("blade_gap")
    x_blade_out = x_blade_in + q("blade_t")
    x_sock_pos = x_blade_out + q("clr_mate")
    x_out_pos = x_sock_pos + q("sock_wall")
    y_catch = q("root_len") + q("hook_dist")
    assert m.getObject("L4_M_slits_pocket") is not None, "no male slit feature"
    _empty(sf, _box(half_body, x_blade_in, q("root_len") + q("root_fillet"), q("blade_end"),
                    0, h_body), "latch slot")
    win_clr_z = q("clr_mate") + 0.25
    _empty(sm, _box(x_sock_pos, x_out_pos, q("win_front"), y_catch + q("clr_axial"),
                    q("hook_inset") - win_clr_z,
                    h_body - q("hook_inset") + win_clr_z), "window")
    for dy, held in ((0.1, False), (0.5, True)):    # the latch holds after the axial play
        p = sf.copy(); p.translate(V(0, dy, 0))
        v = p.common(sm).Volume
        print("female pulled +Y %.1f: common %.4f" % (dy, v))
        assert (v > 0.05) if held else (v < 1e-6), ("pulled", dy, v)
    overlap = x_blade_out + q("hook_h") - x_sock_pos
    strain = 1.5*q("blade_t")*0.8/q("hook_dist")**2
    print("hook overlap %.3f, blade root strain %.4f" % (overlap, strain))
    assert 0.5 - 1e-9 <= overlap <= q("blade_gap") - 0.4 + 1e-9, ("hook overlap", overlap)
    assert strain <= 0.02
    assert q("pad_y0") > q("sock_depth"), "pad front is not behind the socket mouth"
    assert x_blade_out + q("pad_out") - x_out_pos >= 1.5, "pad face too close to the socket"
    latch_features(f, m, sf, sm)
    latch_release(f, sf)
    for d, s, sg in ((f, sf, 1), (m, sm, -1)):
        tongue_checks(d, s, sg)


def tab_boxes(d, sg):
    """The expected break-off tabs, slit by slit (k = 0..N): tab_n equally spaced ones and
    one more that ends tab_gap short of the tongue tip.
    loose plates, tab_gap short of both slit faces in X, tab_t along Y, Z 0..tab_h. The two
    outer slits have the side walls over them: there Z stops tab_gap inside on each face.
    sg: +1 female, -1 male (Y -> -Y). Values from the primitive Params."""
    q = lambda a: val(d, a)
    N, pitch, n = int(round(q("N"))), q("pitch"), int(round(q("tab_n")))
    w = pitch - q("tongue_w") - 2*q("tab_gap")
    t, h, gap = q("tab_t"), q("tab_h"), q("tab_gap")
    catch = q("lip_t") + q("house_l") + q("clr_axial")
    root, end = catch - q("tongue_len"), catch + q("tongue_tail")
    out = []
    for k in range(N + 1):
        xc = (k - N/2.0)*pitch
        z0, z1 = (gap, h - gap) if k in (0, N) else (0.0, h)
        ys = [root + j*(end - root)/(n + 1) for j in range(1, n + 1)] + [end - gap - t/2]
        for yc in (sg*y for y in ys):
            out.append(_box(xc - w/2, xc + w/2, yc - t/2, yc + t/2, z0, z1))
    return out


def tab_checks(d, s, sg):
    """The tabs are loose plates in the body "Tabs": right size and place, tab_gap from the
    part on both slit faces and touching nothing. The part itself has nothing in the slit."""
    part = "female" if sg > 0 else "male"
    q = lambda a: val(d, a)
    n, gap, h = int(round(q("tab_n"))) + 1, q("tab_gap"), q("tab_h")       # n per slit
    slit = q("pitch") - q("tongue_w")
    assert gap >= 0.1 - 1e-9, "the gap is thinner than one 0.1 layer"
    assert slit - 2*gap >= 0.2 - 1e-9, "the tab is thinner than two 0.1 layers"
    plates = d.getObject("Tabs")
    assert plates is not None, part + ": no Tabs body"
    solids = plates.Shape.Solids
    boxes = tab_boxes(d, sg)
    assert len(solids) == len(boxes) == (int(round(q("N"))) + 1)*n, (
        part, "tabs: %d, expected %d" % (len(solids), len(boxes)))
    for i, b in enumerate(boxes):
        k, j = divmod(i, n)
        tag = "%s slit %d tab %d" % (part, k, j + 1)
        c, bb = b.BoundBox.Center, b.BoundBox
        hit = [t for t in solids if (t.BoundBox.Center - c).Length < 1e-3]
        assert len(hit) == 1, tag + ": not there"
        t = hit[0]
        tb = t.BoundBox
        assert t.isValid() and all(close(a, w) for a, w in zip(
            (tb.XLength, tb.YLength, tb.ZLength), (bb.XLength, bb.YLength, bb.ZLength))), (
            tag, "size", tb)
        assert abs(t.Volume - b.Volume) < 1e-6, (tag, "not a full plate", t.Volume)
        dist = t.distToShape(s)[0]
        assert close(dist, gap), (tag, "distance to the part", dist)
        # A slit face on both sides. At the tip the tongue starts above the nail step.
        z_low = max(bb.ZMin, q("nail_h")) if j == n - 1 else bb.ZMin
        for z in (z_low + 0.05, bb.ZMax - 0.05):
            for sx in (-1, 1):
                assert inside(s, V(c.x + sx*(slit/2 + 0.01), c.y, z)), (tag, "open side", sx, z)
        _empty(s, _box(c.x - slit/2, c.x + slit/2, bb.YMin, bb.YMax, 0, h), tag + ": slit")
    assert plates.Shape.common(s).Volume < 1e-9, part + ": a tab overlaps the part"
    ys = [round(sg*b.BoundBox.Center.y, 3) for b in boxes[:n]]
    b0, b1 = boxes[0].BoundBox, boxes[n].BoundBox       # an outer and an inner slit
    print(part, "%d loose tabs, X %.2f x Y %.2f x Z %.2f (outer slits Z %.2f), gap %.2f, "
          "centers |Y| %s" % (len(solids), b1.XLength, b1.YLength, b1.ZLength, b0.ZLength,
                              gap, ys))


def tie_checks(d, s, sg):
    """Cable-tie notches, top and bottom of each relief wall: depth tie_d, tie_w long.
    The male -X wall reaches x_out_neg; its +X wall stands on Z 0 (no skirt)."""
    q = lambda a: val(d, a)
    part = "female" if sg > 0 else "male"
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    td, bl = q("tie_d"), q("body_len")
    y0 = bl + (3.2 if sg > 0 else 0.6)
    y1 = y0 + q("tie_w")
    rear = bl + (q("relief_len_f") if sg > 0 else q("relief_len"))
    assert y1 < rear - 0.3, ("tie notch reaches the rear end", y1, rear)
    ya, yb = (y0, y1) if sg > 0 else (-y1, -y0)
    if sg > 0:                                  # walls: (x0, x1, bottom Z)
        walls = ((-half_body, -half_cav, 0.0), (half_cav, half_body - q("wall_step"), 0.0))
        assert y0 > q("guard_y0") + q("guard_t"), "female tie notch cuts the guard"
    else:
        x_neg = -(half_body + q("clr_mate") + q("sock_wall"))
        walls = ((x_neg, -half_cav, -q("clr_mate") - q("sock_floor")),
                 (half_cav, half_body, 0.0))
    for x0, x1, zb in walls:
        tag = "%s tie notch at X %.2f" % (part, x0)
        _empty(s, _box(x0, x1, ya, yb, zb, zb + td), tag + " bottom")
        _empty(s, _box(x0, x1, ya, yb, h_body - td, h_body), tag + " top")
        for x in (x0 + 0.05, (x0 + x1)/2, x1 - 0.05):
            assert inside(s, V(x, (ya + yb)/2, zb + td + 0.05)), tag + " bottom too deep"
            assert inside(s, V(x, (ya + yb)/2, h_body - td - 0.05)), tag + " top too deep"
            for y in (ya - 0.05, yb + 0.05):    # wall before and after the notch
                assert inside(s, V(x, y, zb + td/2)), (tag + " bottom too long", y)
                assert inside(s, V(x, y, h_body - td/2)), (tag + " top too long", y)


def mark_checks(d, s, sg):
    """Pin-1 mark on the top, on the pin-1 (-X) side: equilateral triangle, side
    mark_size, height mark_h. Female: on the body top, apex at Y mark_yf (points to the
    male). Male: on the socket roof, base at Y mark_ym (points to the socket mouth)."""
    q = lambda a: val(d, a)
    part = "female" if sg > 0 else "male"
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    a, h = q("mark_size"), q("mark_h")
    L = a*math.sqrt(3)/2
    if sg > 0:
        xc, y0, z0 = -(half_body - q("mark_insf")), q("mark_yf"), h_body
        apex, base = y0, y0 + L
        assert y0 >= q("sock_depth"), "female mark goes into the socket"
        assert y0 + L <= q("body_len"), "female mark over the relief gap"
    else:
        xc = -(half_body + q("clr_mate") + q("sock_wall")) + q("mark_insm")
        y0, z0 = q("mark_ym"), h_body + q("key_h") + q("clr_mate") + q("key_cap")
        apex, base = y0 + L, y0
    assert xc + a/2 < 0, "mark is not on the pin-1 side"
    v = s.common(_box(xc - a/2, xc + a/2, y0, y0 + L, z0, z0 + h)).Volume
    exp = math.sqrt(3)/4*a*a*h
    assert abs(v - exp) < 1e-4, "%s mark volume %.5f != %.5f" % (part, v, exp)
    yc = apex + (base - apex)*2/3                        # centroid
    assert inside(s, V(xc, yc, z0 + h/2)), part + " mark: centroid"
    assert not inside(s, V(xc, yc, z0 + h + 0.05)), part + " mark: too high"
    for sx in (-1, 1):
        x = xc + sx*(a/2 - 0.1)
        assert not inside(s, V(x, apex + (base - apex)*0.1, z0 + h/2)), part + " mark: apex side"
        assert inside(s, V(x, apex + (base - apex)*0.97, z0 + h/2)), part + " mark: base side"


def whole_bbox(f, sf, sm):
    """Bounding box of the finished parts (values from the primitive Params)."""
    q = lambda a: val(f, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_out = half_body + q("blade_gap") + q("blade_t")
    side = q("clr_mate") + q("sock_wall")
    bbox_is(sf, -half_body, x_blade_out + q("pad_out") + q("ridge_h"),
            0, q("body_len") + q("relief_len_f"), 0, h_body + q("key_h"))
    bbox_is(sm, -(half_body + side), x_blade_out + side,
            -(q("body_len") + q("relief_len")), q("sock_depth"), -q("clr_mate") - q("sock_floor"),
            h_body + q("key_h") + q("clr_mate") + q("key_cap") + q("mark_h"))
    for part, s in (("female", sf), ("male", sm)):
        b = s.BoundBox
        print("%s size X %.2f Y %.2f Z %.2f, volume %.1f mm3"
              % (part, b.XLength, b.YLength, b.ZLength, s.Volume))


def detail_checks(f, m):
    """The stage-5 assertions: loose tabs, tie notches, pin-1 mark, whole bbox and mated
    common."""
    sf, sm = shape(f), shape(m)
    for d in (f, m):
        sks = [o for o in d.Objects
               if o.TypeId == "Sketcher::SketchObject" and o.Name.startswith("D5_")]
        assert sks, "%s: no D5_ sketches" % d.Name
        for o in sks:
            assert o.solve() == 0 and o.FullyConstrained, "%s not fully constrained" % o.Name
    for d, s, sg in ((f, sf, 1), (m, sm, -1)):
        assert s.isValid() and len(s.Solids) == 1, "%s: not one valid solid" % d.Name
        tab_checks(d, s, sg)
        tie_checks(d, s, sg)
        mark_checks(d, s, sg)
    whole_bbox(f, sf, sm)
    assert sf.common(sm).Volume < 1e-6, ("mated interference", sf.common(sm).Volume)


def stage5(f, m):
    from . import female, male, run      # here, not at the top: run imports checks
    detail_checks(f, m)
    for clr in (0.15, 0.35):                    # Review Focus 4: the user tunes clr_x
        f2, m2 = run.main(stage=4, n=int(round(val(f, "N"))), overrides={"clr_x": clr},
                          save=False, suffix="_chk")
        female.stage5_details(f2.getObject("Body"))     # and the tabs stay correct
        male.stage5_details(m2.getObject("Body"))
        detail_checks(f2, m2)
        print("clr_x %.2f PASS" % clr)
        for d in (f2, m2):
            App.closeDocument(d.Name)


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4, 5: stage5}
