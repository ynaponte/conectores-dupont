"""Stage checks. m = male document (plug), f = female document (socket)."""
import bisect
import math

import FreeCAD as App
import Part

from .lib import inside, shape, val, width_x, ymax, zmax

V = App.Vector

SKETCHES = {
    "male": ("S1_M_plan", "S1_M_front", "S1_M_tongue"),
    "female": ("S1_F_plan", "S1_F_front", "S1_F_tongue"),
}


def close(a, b):
    return abs(a - b) < 1e-3


def body_h(d):
    """Height of the body from the primitive Params (male and female differ)."""
    return val(d, "floor_t") + val(d, "house_h") + val(d, "clr_z") + val(d, "wall_roof")


def stage1(m, f):
    for doc, part in ((m, "male"), (f, "female")):
        for n in SKETCHES[part]:
            s = doc.getObject(n)
            assert s is not None, n
            assert s.solve() == 0 and s.FullyConstrained, "%s not fully constrained" % n
    # Expected sizes come from the primitive Params, not from the derived cells (an
    # override of clr_x etc. must still pass, and a wrong derived formula must fail).
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    # Male plan: -X wall face to the top of the thumb-pad ridges.
    blade_side = half_body + q("blade_gap") + q("blade_t")
    assert close(width_x(m, "S1_M_plan"), half_body + blade_side + q("pad_out") + q("ridge_h"))
    assert close(ymax(m, "S1_M_plan"), q("body_len") + q("relief_len_m"))
    # Female front: x_out_neg..x_out_pos (not symmetric), top at z_out_top.
    side = q("clr_mate") + q("sock_wall")
    assert close(width_x(f, "S1_F_front"), (half_body + side) + (blade_side + side))
    assert close(zmax(m, "S1_M_front"), body_h(m))                  # flat top
    assert close(zmax(f, "S1_F_front"),
                 body_h(f) + val(f, "key_h") + q("clr_mate") + val(f, "key_cap"))


# Last blocking feature of each part. Its Shape is the Body at the end of stage 2.
BLOCKING_TIP = {"male": "B2_M_guard_pad", "female": "B2_F_socket_pad"}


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


def stage2(m, f):
    bm, bf = blocking(m, "male"), blocking(f, "female")
    for doc, tip in ((m, bm), (f, bf)):
        for shp in (tip, shape(doc)):
            assert shp.isValid() and len(shp.Solids) == 1, "%s: not one valid solid" % doc.Name
        for s in doc.Objects:
            if s.Name.startswith(("B2_", "C3_", "L4_", "D5_")) and s.TypeId == "Sketcher::SketchObject":
                assert s.solve() == 0 and s.FullyConstrained, "%s not fully constrained" % s.Name
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body, h_female = body_h(m), body_h(f)
    x_blade_in = half_body + q("blade_gap")
    x_blade_out = x_blade_in + q("blade_t")
    side = q("clr_mate") + q("sock_wall")
    x_out_neg = -(half_body + side)
    # No ridges and no hook yet: the thumb pad face is the +X end. The top is flat.
    bbox_is(bm, -half_body, x_blade_out + q("pad_out"),
            0, q("body_len") + q("relief_len_m"), 0, h_body)
    bbox_is(bf, x_out_neg, x_blade_out + side,
            -(q("body_len") + q("relief_len")), q("sock_depth"),
            -q("clr_mate") - q("sock_floor"),
            h_female + val(f, "key_h") + q("clr_mate") + val(f, "key_cap"))
    # Female rear: the -X face is at x_out_neg, the +X face at W_body/2.
    sec = Part.Compound(bf.slice(V(0, 1, 0), -10.0)).BoundBox
    assert close(sec.XMin, x_out_neg) and close(sec.XMax, half_body), (sec.XMin, sec.XMax)
    assert close(sec.ZMax, h_female), ("female rear top", sec.ZMax)
    # The male blade is a separate prong: the slot is empty from the root block to the
    # guard, and the blade end is free of the guard.
    for x0, x1, y0, y1 in ((half_body, x_blade_in, q("root_len"), q("guard_y0")),
                           (half_body, x_blade_out, q("blade_end"), q("guard_y0"))):
        gap = Part.makeBox(x1 - x0, y1 - y0, h_body, V(x0, y0, 0))
        assert bm.common(gap).Volume < 1e-6, ("slot not empty", x0, x1, y0, y1)
    zm = h_body/2
    for name, p in (
        ("root block", V(half_body + q("blade_gap")/2, q("root_len")/2, zm)),
        ("blade", V(x_blade_out - q("blade_t")/2, 8.0, zm)),
        ("thumb pad", V(x_blade_out + q("pad_out")/2, 16.5, zm)),
        ("guard", V(x_blade_in, q("guard_y0") + q("guard_t")/2, zm)),
    ):
        assert inside(bm, p), name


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

    sign: +1 male (cavity at +Y), -1 female (cavity at -Y).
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


def _rigid(m):
    """The male without the flexible blade and what hangs on it."""
    q = lambda a: val(m, a)
    return shape(m).cut(_box(q("W_body")/2 + 0.001, 20, q("root_len"), 30, -2, 8))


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


def support_boxes(d):
    """Where slicer support is accepted on the female: the +X relief walls (X > 0,
    |Y| > body_len)."""
    big, eps = 1000.0, 1e-6
    return [App.BoundBox(eps, -big, -big, big, -val(d, "body_len") - eps, big)]


def floating_check(f, sf):
    """Print floating_lines of the female. A positive control without support boxes, then
    the places that must report nothing. (The male prints on Z 0: see bed_print_check.)"""
    q = lambda a: val(f, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    x_out_neg = -(half_body + q("clr_mate") + q("sock_wall"))
    starts = floating_starts(sf)                    # one probe run for both lists
    raw = floating_lines(sf, starts=starts)
    rest = floating_lines(sf, support_boxes(f), starts=starts)
    print("female floating_lines (x, z, y_start, y_end), no support:", raw)
    print("female floating_lines, with support boxes:", rest)
    assert not [l for l in rest if close(l[0], x_out_neg)], "female -X rear edge floats"
    if f.getObject("L4_F_slits_pocket") is None:        # later: see detail_checks
        # The female +X relief wall starts in the air (it needs the support box) ...
        rear = -(q("body_len") + q("relief_len"))
        assert any(close(x, half_cav) and close(z, 0) and close(y0, rear)
                   for x, z, y0, y1 in raw), "floating_lines misses the female relief wall"
        # ... and nothing else under the +X wall does.
        under = [l for l in rest
                 if half_cav - 1e-3 <= l[0] <= half_body + 1e-3 and l[1] <= 1e-3]
        assert not under, ("female +X wall floats", under)


def cavity_features(m, f, sm, sf):
    """Relief gaps, male +X wall step, female recess and stepped socket (expected values
    from the primitive Params)."""
    q = lambda a: val(m, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    h_body, h_female = body_h(m), body_h(f)
    key_x, key_h = val(f, "key_x"), val(f, "key_h")
    cm, depth, bl = q("clr_mate"), q("sock_depth"), q("body_len")
    z_bot = -cm - q("sock_floor")
    rear_m, rear_f = bl + q("relief_len_m"), bl + q("relief_len")
    _empty(sm, _box(-half_cav, half_cav, bl, rear_m, 0, h_body), "male relief gap")
    _empty(sf, _box(-half_cav, half_cav, -rear_f, -bl, z_bot, h_female), "female relief gap")
    # +X wall step: full height, but the guard stays joined to the wall.
    x_step = half_body - q("wall_step")
    gy0, gy1 = q("guard_y0"), q("guard_y0") + q("guard_t")
    for y0, y1 in ((q("wall_step_y"), gy0), (gy1, rear_m)):
        _empty(sm, _box(x_step, half_body, y0, y1, 0, h_body), "+X wall step Y %.1f" % y0)
    _full(sm, _box(x_step, half_body, gy0, gy1, 0, h_body), "guard junction")
    assert inside(sm, V((half_cav + x_step)/2, rear_m - 0.5, h_body/2)), "+X relief wall"
    assert inside(sm, V(half_body - q("wall_step")/2, q("wall_step_y") - 0.5, h_body/2)), \
        "+X wall before the step"
    # Female recess under the tongues, open to the +X face (no skirt on +X).
    yr = q("lip_t") + q("house_l") + q("clr_axial") - q("tongue_len")
    _empty(sf, _box(-half_cav, half_body, -rear_f, -yr, z_bot, 0), "female recess")
    _full(sf, _box(-(half_body + cm + q("sock_wall")), -half_cav, -bl, 0, z_bot, 0), "-X skirt")
    assert inside(sf, V(0, -yr + 0.3, z_bot/2)), "female floor block in front of the recess"
    # Socket: stepped inner profile, higher on the blade side.
    x_neg = -(half_body + cm)
    x_pos = half_body + q("blade_gap") + q("blade_t") + cm
    x_key = key_x - cm
    z_top, z_key = h_female + cm, h_female + key_h + cm
    _empty(sf, _box(x_neg, x_pos, 0, depth, -cm, z_top), "socket")
    _empty(sf, _box(x_key, x_pos, 0, depth, z_top, z_key), "socket key room")
    _full(sf, _box(x_neg, x_key, 0, depth, z_top, z_key), "low socket roof")


def stage3(m, f):
    sm, sf = shape(m), shape(f)
    for s in (sm, sf):
        assert s.isValid() and len(s.Solids) == 1
    assert sm.common(sf).Volume < 1e-6, ("mated interference", sm.common(sf).Volume)
    rigid = _rigid(m)
    for k in range(15):                             # pulling out the correct male
        p = rigid.copy(); p.translate(V(0, k, 0))
        v = p.common(sf).Volume
        assert v < 1e-6, ("male blocked at +Y", k, v)
    for d, s, sg in ((m, sm, 1), (f, sf, -1)):
        for h in housings(d, sg):
            assert s.common(h).Volume < 1e-6, ("housing does not fit", sg)
        for h in housings(d, sg, dy=-0.3):          # into the lip
            assert s.common(h).Volume > 0.01, ("no lip", sg)
    for pin in (5.5, 6.0, 6.5):                     # Review Focus 5
        lip, ax = val(m, "lip_t"), val(m, "clr_axial")
        assert pin - lip <= val(f, "sock_depth") - 3.0
        assert pin - 2*lip - 3*ax >= 3.0
    cavity_features(m, f, sm, sf)
    floating_check(f, sf)


def tongue_layout(d, sg):
    """(slits, tongues) as lists of (x0, x1), from the primitive Params. On the male the
    outer slits end at the cavity walls and the outer tongues are narrower."""
    N, pitch, tw = int(round(val(d, "N"))), val(d, "pitch"), val(d, "tongue_w")
    sw, hw = pitch - tw, (N*pitch + val(d, "clr_x"))/2
    mid = [(k - N/2.0)*pitch for k in range(N + 1)]
    slits = [(x - sw/2, x + sw/2) for x in mid]
    if sg > 0:
        slits[0], slits[-1] = (-hw, -hw + sw), (hw - sw, hw)
    return slits, [(slits[i][1], slits[i + 1][0]) for i in range(N)]


def tongues_free(d, s, sg):
    """Each tongue is a free beam, held only at its root (values from Params, not sketches).

    sg: +1 male (tongues at +Y), -1 female (tongues at -Y).
    """
    q = lambda a: val(d, a)
    slits, tongues = tongue_layout(d, sg)
    hw = (q("N")*q("pitch") + q("clr_x"))/2
    fl, hh = q("floor_t"), q("tongue_hook_h")
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    yr, ye = yc - q("tongue_len"), yc + q("tongue_tail")
    ys = lambda a, b: (min(sg*a, sg*b), max(sg*a, sg*b))   # Y range at the part side
    part = "male" if sg > 0 else "female"
    for k, (xa, xb) in enumerate(slits):                   # open over the full tongue length
        _empty(s, _box(xa, xb, *ys(yr, ye), 0, fl), "%s slit %d" % (part, k))
        # Hook band: no material joins two hooks, or an outer hook to the cavity wall.
        x0, x1 = max(xa, -hw), min(xb, hw)
        _empty(s, _box(x0, x1, *ys(yr, ye), fl, fl + hh), "%s hook gap %d" % (part, k))
    # Floor removed behind the tongue ends.
    _empty(s, _box(-hw, hw, *ys(ye, q("body_len")), 0, fl), "%s floor behind tongues" % part)
    if sg < 0:                                             # female: recess under the tongues
        _empty(s, _box(-hw, hw, *ys(yr, q("body_len")), -q("clr_mate") - q("sock_floor"), 0),
               "female recess under the tongues")
    hf = q("tongue_hook_flat")
    for i, (xa, xb) in enumerate(tongues):
        tag = "%s tongue %d" % (part, i)
        if sg > 0:                                         # full to the tip, above the chamfers
            _full(s, _box(xa, xb, *ys(yr, ye), q("slit_chf"), fl), tag)
        else:
            nl, nh = q("nail_l"), q("nail_h")
            _full(s, _box(xa, xb, *ys(yr, ye - nl), 0, fl), tag)
            _empty(s, _box(xa, xb, *ys(ye - nl, ye), 0, nh), tag + " nail step")
        _full(s, _box(xa, xb, *ys(yc, yc + hf), fl, fl + hh), tag + " hook")
        assert inside(s, V((xa + xb)/2, sg*(yr - 0.1), fl/2)), tag + " root"           # attached


def raked_catch(d, s, sg):
    """The tongue catch face leans tongue_rake: its top is d = tongue_hook_h*tan(rake) nearer
    the housing than its foot. d is computed here in Python, not read from the sheet."""
    q = lambda a: val(d, a)
    N, pitch = int(round(q("N"))), q("pitch")
    fl, hh = q("floor_t"), q("tongue_hook_h")
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    dd = hh*math.tan(math.radians(q("tongue_rake")))
    assert close(dd, q("tongue_rake_d")), (dd, q("tongue_rake_d"))
    part = "male" if sg > 0 else "female"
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
    part = "male" if sg > 0 else "female"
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
    ny, nz = hh/length, ramp/length                 # outward normal (male frame)
    ym, zm = y0 + ramp/2, fl + hh/2
    assert inside(s, V(xc, sg*(ym - 0.05*ny), zm - 0.05*nz)), part + ": no material under the ramp"
    assert not inside(s, V(xc, sg*(ym + 0.05*ny), zm + 0.05*nz)), part + ": material above the ramp"
    # Engagement, strain and room for the wire.
    # (The male roof is 0.05 higher, to end on a 0.2 layer: that much less engagement.)
    assert hh - q("clr_z") >= (0.30 if sg > 0 else 0.35) - 1e-9
    assert 1.5*fl*(hh + 0.1)/q("tongue_len")**2 <= 0.020
    assert hh <= (q("house_h") - q("wire_od"))/2 + 1e-9


def latch_release(m, sm):
    """Review Focus 3: the thumb releases the latch. The tail slot is empty, and the blade,
    as an end-loaded cantilever from Y root_len loaded at the pad middle, deflected by
    (hook overlap + 0.1) at the catch, stays inside the gap behind it."""
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_out = half_body + q("blade_gap") + q("blade_t")
    _empty(sm, _box(half_body - q("wall_step"), half_body, q("wall_step_y"), q("blade_end"),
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


def latch_features(m, f, sm, sf):
    """Root fillet, hook and ridges are there; the window has wall around it."""
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body, h_female = body_h(m), body_h(f)
    x_in = half_body + q("blade_gap")
    x_out = x_in + q("blade_t")
    x_sock = x_out + q("clr_mate")
    y_catch = q("root_len") + q("hook_dist")
    zm = h_body/2
    # Concave root fillet in the slot corner (x_blade_in, root_len).
    r, yr, u = q("root_fillet"), q("root_len"), 2**-0.5
    xc, yc = x_in - r, yr + r
    for z in (0.05, zm, h_body - 0.05):
        assert inside(sm, V(x_in - 0.05, yr + 0.05, z)), "root fillet: corner"
        assert inside(sm, V(xc + (r + 0.05)*u, yc - (r + 0.05)*u, z)), "root fillet: outside arc"
        assert not inside(sm, V(xc + (r - 0.05)*u, yc - (r - 0.05)*u, z)), "root fillet: inside arc"
    # Hook: flat of height hook_h, underside at 45 degrees from hook_z0, ramp in front,
    # nothing behind the catch.
    tip, mid = x_out + q("hook_h"), y_catch - q("hook_flat")/2
    z0, z1 = q("hook_z0"), h_body - q("hook_inset")
    z_full = z0 + q("hook_h")
    _full(sm, _box(x_out, tip, y_catch - q("hook_flat"), y_catch, z_full, z1), "hook flat")
    for u, z in ((0.2, z0 + 0.2), (0.5, z0 + 0.5), (0.8, z0 + 0.8)):
        assert inside(sm, V(x_out + u, mid, z + 0.05)), "hook underside: material above"
        assert not inside(sm, V(x_out + u, mid, z - 0.05)), "hook underside: void below"
    assert z1 - z_full >= 2.5, ("hook height in full engagement", z1 - z_full)
    _empty(sm, _box(x_out, tip, y_catch, q("pad_y0"), 0, h_body), "behind the catch face")
    for lo, hi in ((0, z0), (z1, h_body)):
        _empty(sm, _box(x_out, tip, yr, q("pad_y0"), lo, hi), "hook Z inset")
    y_ramp = y_catch - q("hook_flat") - q("hook_ramp")
    _empty(sm, _box(x_out, tip, yr, y_ramp, 0, h_body), "before the ramp")
    ya = y_ramp + q("hook_ramp")/2
    assert inside(sm, V(x_out + q("hook_h")/2 - 0.05, ya + 0.05, zm)), "hook ramp: under"
    assert not inside(sm, V(x_out + q("hook_h")/2 + 0.05, ya - 0.05, zm)), "hook ramp: over"
    assert not inside(sm, V(tip + 0.05, mid, zm)), "hook too high"
    # Two thumb ridges, full height, with a gap between them.
    face = x_out + q("pad_out")
    for k in (0, 1):
        y0 = q("ridge_y") + k*q("ridge_step")
        _full(sm, _box(face, face + q("ridge_h"), y0, y0 + q("ridge_w"), 0, h_body), "ridge %d" % k)
    gap_y = q("ridge_y") + q("ridge_w") + 0.01
    _empty(sm, _box(face, face + q("ridge_h"), gap_y, q("ridge_y") + q("ridge_step") - 0.01,
                    0, h_body), "between the ridges")
    # Window: wall in front of it, behind it, above and below.
    x_wall = x_sock + q("sock_wall")
    win_clr_z = q("clr_mate") + 0.25
    wz0 = val(f, "hook_inset") - win_clr_z
    wz1 = h_female - val(f, "hook_inset") + win_clr_z
    wy0, wy1 = q("win_front"), y_catch + q("clr_axial")
    _full(sf, _box(x_sock, x_wall, wy1, q("sock_depth"), wz0, wz1), "wall behind the window")
    _full(sf, _box(x_sock, x_wall, 0, wy0, wz0, wz1), "wall before the window")
    _full(sf, _box(x_sock, x_wall, wy0, wy1, 0, wz0), "wall under the window")
    _full(sf, _box(x_sock, x_wall, wy0, wy1, wz1, h_female), "wall over the window")
    # The free play of the male in Z inside the socket: from its floor to its low roof. At
    # both ends of it the hook keeps WIN_TOL above and below, for print tolerance.
    WIN_TOL = 0.2
    hook = sm.common(_box(x_out, tip, y_ramp, y_catch, 0, h_body))
    play = (-q("clr_mate"), h_female + q("clr_mate") - h_body)
    assert play[1] >= 0.15 - 1e-9, ("male too tall for the socket", play)
    for dz, tol in ((play[0], -WIN_TOL), (play[1], WIN_TOL)):
        p = hook.copy(); p.translate(V(0, 0, dz + tol))
        v = p.common(sf).Volume
        assert v < 1e-6, ("window room around the hook, male shifted in Z", dz, tol, v)


def stage4(m, f):
    sm, sf = shape(m), shape(f)
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    x_blade_in = half_body + q("blade_gap")
    x_blade_out = x_blade_in + q("blade_t")
    x_sock_pos = x_blade_out + q("clr_mate")
    x_out_pos = x_sock_pos + q("sock_wall")
    y_catch = q("root_len") + q("hook_dist")
    assert f.getObject("L4_F_slits_pocket") is not None, "no female slit feature"
    _empty(sm, _box(half_body, x_blade_in, q("root_len") + q("root_fillet"), q("blade_end"),
                    0, h_body), "latch slot")
    win_clr_z = q("clr_mate") + 0.25
    _empty(sf, _box(x_sock_pos, x_out_pos, q("win_front"), y_catch + q("clr_axial"),
                    val(f, "hook_inset") - win_clr_z,
                    body_h(f) - val(f, "hook_inset") + win_clr_z), "window")
    for dy, held in ((0.1, False), (0.5, True)):    # the latch holds after the axial play
        p = sm.copy(); p.translate(V(0, dy, 0))
        v = p.common(sf).Volume
        print("male pulled +Y %.1f: common %.4f" % (dy, v))
        assert (v > 0.05) if held else (v < 1e-6), ("pulled", dy, v)
    overlap = x_blade_out + q("hook_h") - x_sock_pos
    strain = 1.5*q("blade_t")*0.8/q("hook_dist")**2
    print("hook overlap %.3f, blade root strain %.4f" % (overlap, strain))
    assert 0.5 - 1e-9 <= overlap <= q("blade_gap") - 0.4 + 1e-9, ("hook overlap", overlap)
    assert strain <= 0.02
    assert q("pad_y0") > q("sock_depth"), "pad front is not behind the socket mouth"
    assert x_blade_out + q("pad_out") - x_out_pos >= 1.5, "pad face too close to the socket"
    latch_features(m, f, sm, sf)
    latch_release(m, sm)
    for d, s, sg in ((m, sm, 1), (f, sf, -1)):
        tongue_checks(d, s, sg)


def tab_boxes(d, sg):
    """The expected break-off tabs, slit by slit (k = 0..N): tab_n equally spaced ones and
    one more that ends tab_gap short of the tongue tip.
    loose plates, tab_gap short of both slit faces in X, tab_t along Y, Z 0..tab_h. The two
    outer slits have the side walls over them: there Z stops tab_gap inside on each face.
    sg: +1 male, -1 female (Y -> -Y). Values from the primitive Params."""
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
    part = "male" if sg > 0 else "female"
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
    The female -X wall reaches x_out_neg; its +X wall stands on Z 0 (no skirt)."""
    q = lambda a: val(d, a)
    part = "male" if sg > 0 else "female"
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    td, bl = q("tie_d"), q("body_len")
    y0 = bl + (3.2 if sg > 0 else 0.6)
    y1 = y0 + q("tie_w")
    rear = bl + (q("relief_len_m") if sg > 0 else q("relief_len"))
    assert y1 < rear - 0.3, ("tie notch reaches the rear end", y1, rear)
    ya, yb = (y0, y1) if sg > 0 else (-y1, -y0)
    if sg > 0:                                  # walls: (x0, x1, bottom Z)
        walls = ((-half_body, -half_cav, 0.0), (half_cav, half_body - q("wall_step"), 0.0))
        assert y0 > q("guard_y0") + q("guard_t"), "male tie notch cuts the guard"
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


def mark_checks(d, s):
    """Pin-1 mark of the female, on the socket roof, on the pin-1 (-X) side: equilateral
    triangle, side mark_size, height mark_h, base at Y mark_yf (points to the socket
    mouth)."""
    q = lambda a: val(d, a)
    part = "female"
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    a, h = q("mark_size"), q("mark_h")
    L = a*math.sqrt(3)/2
    xc = -(half_body + q("clr_mate") + q("sock_wall")) + q("mark_insf")
    y0, z0 = q("mark_yf"), h_body + q("key_h") + q("clr_mate") + q("key_cap")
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


def whole_bbox(m, f, sm, sf):
    """Bounding box of the finished parts (values from the primitive Params)."""
    q = lambda a: val(m, a)
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    x_blade_out = half_body + q("blade_gap") + q("blade_t")
    side = q("clr_mate") + q("sock_wall")
    bbox_is(sm, -half_body, x_blade_out + q("pad_out") + q("ridge_h"),
            0, q("body_len") + q("relief_len_m"), 0, body_h(m))
    bbox_is(sf, -(half_body + side), x_blade_out + side,
            -(q("body_len") + q("relief_len")), q("sock_depth"), -q("clr_mate") - q("sock_floor"),
            body_h(f) + val(f, "key_h") + q("clr_mate") + val(f, "key_cap") + val(f, "mark_h"))
    for part, s in (("male", sm), ("female", sf)):
        b = s.BoundBox
        print("%s size X %.2f Y %.2f Z %.2f, volume %.1f mm3"
              % (part, b.XLength, b.YLength, b.ZLength, s.Volume))


LAYER = 0.2


def layer_faces(s, z):
    """The cross-section of s at height z, as one compound of faces."""
    b = s.BoundBox
    plane = Part.makePlane(b.XLength + 2, b.YLength + 2, V(b.XMin - 1, b.YMin - 1, z))
    return Part.Compound(plane.common(s).Faces)


def unsupported(s, bridges=()):
    """Overhangs of s printed on Z 0 without supports: [(layer bottom Z, reach, box)] of the
    regions that go more than one layer height (45 degrees) past the layer below; sqrt(2)
    more is allowed, the diagonal where two 45 degree chamfers meet at a corner. Each layer
    is cut at its middle, as a slicer does. bridges: boxes (shapes) where the material spans
    between two sides, left out."""
    out = []
    n = int(round(s.BoundBox.ZMax/LAYER))
    prev = layer_faces(s, LAYER/2)
    for i in range(1, n):
        cur = layer_faces(s, (i + 0.5)*LAYER)
        new = cur.cut(prev)
        for b in bridges:
            new = new.cut(b)
        for face in new.Faces:
            if face.Area < 1e-6:
                continue
            pts = [p for e in face.Edges for p in e.discretize(9)]
            low = prev.copy(); low.translate(V(0, 0, LAYER))
            reach = max(Part.Vertex(p).distToShape(low)[0] for p in pts)
            if reach > LAYER*math.sqrt(2) + 1e-3:
                bb = face.BoundBox
                out.append((round(i*LAYER, 2), round(reach, 3),
                            [round(v, 2) for v in (bb.XMin, bb.XMax, bb.YMin, bb.YMax)]))
        prev = cur
    return out


def bed_print_check(m, sm):
    """The male prints on Z 0 in 0.2 layers without supports: every horizontal face is on
    a layer, only the three bridges span air, the slits stay open on the first layer."""
    q = lambda a: val(m, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    for face in sm.Faces:
        b = face.BoundBox
        if b.ZLength < 1e-6:
            assert close(b.ZMin/LAYER, round(b.ZMin/LAYER)), ("face off the layers", b.ZMin)
    z_roof = q("floor_t") + q("house_h") + q("clr_z")
    y0 = q("body_len") + 3.2
    bridges = [
        _box(-half_cav, half_cav, q("lip_t"), q("body_len"), z_roof, z_roof + LAYER),
        _box(-half_cav, half_cav, 0, q("lip_t"), z_roof - q("lip_in"), z_roof - q("lip_in") + LAYER),
        _box(-half_body, half_body, y0, y0 + q("tie_w"), q("tie_d"), q("tie_d") + LAYER),
    ]
    assert len(unsupported(sm)) >= 3, "unsupported() misses the bridges"
    bad = unsupported(sm, bridges)
    assert not bad, ("overhang without support", bad)
    # Slits: at least 0.8 everywhere, 1.0 or more in the middle of the first layer.
    slits, tongues = tongue_layout(m, +1)
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    yr, ye = yc - q("tongue_len"), yc + q("tongue_tail")
    c, z = q("slit_chf"), LAYER/2
    for k, (xa, xb) in enumerate(slits):
        assert xb - xa >= 0.8 - 1e-6, ("slit too narrow", k, xb - xa)
        lo = xa - (c - z if k else 0)
        hi = xb + (c - z if k < len(slits) - 1 else 0)
        assert hi - lo >= 1.0, ("first layer slit", k, hi - lo)
        _empty(sm, _box(lo, hi, yr, ye, 0, z), "first layer of slit %d" % k)
    first = [xb - xa - 2*(c - z) for xa, xb in tongues]
    assert min(first) >= 0.8, ("tongue base too thin on the bed", first)
    print("male bed print: slits %.2f (first layer %.2f inner, %.2f outer), tongue widths %s, "
          "on the bed %s" % (slits[1][1] - slits[1][0], slits[1][1] - slits[1][0] + 2*(c - z),
                             slits[0][1] - slits[0][0] + c - z,
                             [round(b - a, 2) for a, b in tongues], [round(v, 2) for v in first]))
    # Outer edges that enter the socket.
    e, bc = 0.02, q("bed_chf")
    x_out = half_body + q("blade_gap") + q("blade_t")
    for x, sx in ((-half_body, 1), (x_out, -1)):
        assert not inside(sm, V(x + sx*(bc/2 - e), 5.0, bc/2 - e)), ("no bed chamfer at X", x)
        assert inside(sm, V(x + sx*(bc/2 + e), 5.0, bc/2 + e)), ("bed chamfer too big at X", x)
    assert not inside(sm, V(0, bc/2 - e, bc/2 - e)), "no bed chamfer at the front"
    assert inside(sm, V(0, bc/2 + e, bc/2 + e)), "bed chamfer too big at the front"


def detail_checks(m, f):
    """The stage-5 assertions: tie notches, female tabs and pin-1 mark, printability of the
    male, whole bbox and mated common."""
    sm, sf = shape(m), shape(f)
    for d in (m, f):
        sks = [o for o in d.Objects
               if o.TypeId == "Sketcher::SketchObject" and o.Name.startswith("D5_")]
        assert sks, "%s: no D5_ sketches" % d.Name
        for o in sks:
            assert o.solve() == 0 and o.FullyConstrained, "%s not fully constrained" % o.Name
    for d, s, sg in ((m, sm, 1), (f, sf, -1)):
        assert s.isValid() and len(s.Solids) == 1, "%s: not one valid solid" % d.Name
        tie_checks(d, s, sg)
    tab_checks(f, sf, -1)
    mark_checks(f, sf)
    assert m.getObject("Tabs") is None, "the male has no tabs"
    bed_print_check(m, sm)
    whole_bbox(m, f, sm, sf)
    assert sm.common(sf).Volume < 1e-6, ("mated interference", sm.common(sf).Volume)


def stage5(m, f):
    from . import male, female, run      # here, not at the top: run imports checks
    detail_checks(m, f)
    for clr in (0.15, 0.35):                    # Review Focus 4: the user tunes clr_x
        m2, f2 = run.main(stage=4, n=int(round(val(m, "N"))), overrides={"clr_x": clr},
                          save=(), suffix="_chk")
        male.stage5_details(m2.getObject("Body"))
        female.stage5_details(f2.getObject("Body"))
        detail_checks(m2, f2)
        print("clr_x %.2f PASS" % clr)
        for d in (m2, f2):
            App.closeDocument(d.Name)


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4, 5: stage5}
