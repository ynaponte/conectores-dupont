"""Stage checks. m = male document (plug), f = female document (socket)."""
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
    """Height of the body from the primitive Params."""
    return val(d, "floor_t") + val(d, "house_h") + val(d, "clr_z") + val(d, "wall_roof")


def sock_top(f):
    """Outside top of the socket (Z z_out_top) from the primitive Params."""
    return body_h(f) + val(f, "clr_mate") + val(f, "sock_roof")


def bed_z(d, sg):
    """Z of the bed face: male (sg = +1) 0, female (sg = -1) under the socket floor."""
    return 0.0 if sg > 0 else -val(d, "clr_mate") - val(d, "sock_floor")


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
    assert close(zmax(f, "S1_F_front"), sock_top(f))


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
            bed_z(f, -1), sock_top(f))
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


def cavity_features(m, f, sm, sf):
    """Relief gaps, male +X wall step, female rear walls and socket (expected values from
    the primitive Params)."""
    q = lambda a: val(m, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    h_body, h_female = body_h(m), body_h(f)
    cm, depth, bl = q("clr_mate"), q("sock_depth"), q("body_len")
    z_bot = bed_z(f, -1)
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
    # Both female side walls stand on the bed, over the full cavity length.
    _full(sf, _box(-(half_body + cm + q("sock_wall")), -half_cav, -bl, 0, z_bot, h_female),
          "female -X wall")
    _full(sf, _box(half_cav, half_body, -bl, 0, z_bot, h_female), "female +X wall")
    # Socket: flat roof.
    x_neg = -(half_body + cm)
    x_pos = half_body + q("blade_gap") + q("blade_t") + cm
    z_top = h_female + cm
    _empty(sf, _box(x_neg, x_pos, 0, depth, -cm, z_top), "socket")
    _full(sf, _box(x_neg, x_pos, 0, depth, z_top, sock_top(f)), "socket roof")


def aperture_checks(m, f, sm, sf):
    """The lip apertures of the mated parts face each other: same width and height, centered
    on the housings in X and in the middle of their room in Z."""
    q = lambda a: val(m, a)
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    z0, z1 = q("floor_t"), q("floor_t") + q("house_h") + q("clr_z")
    y0, y1 = 0.25*q("lip_t"), 0.75*q("lip_t")
    got = []
    for s, ya, yb in ((sm, y0, y1), (sf, -y1, -y0)):
        void = _box(-half_cav, half_cav, ya, yb, z0, z1).cut(s)
        assert len(void.Solids) == 1, "lip aperture: not one opening"
        b = void.BoundBox
        got.append((b.XMin, b.XMax, b.ZMin, b.ZMax))
    print("lip apertures (x0, x1, z0, z1): male %s, female %s"
          % tuple([round(v, 3) for v in g] for g in got))
    assert all(close(a, b) for a, b in zip(*got)), ("lip apertures not aligned", got)
    for x0, x1, za, zb in got:
        assert close(x0 + x1, 0) and close(za + zb, z0 + z1), ("lip aperture off center", got)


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
    aperture_checks(m, f, sm, sf)


def tongue_layout(d):
    """(slits, tongues) as lists of (x0, x1), from the primitive Params. The outer slits end
    at the cavity walls and the outer tongues are narrower."""
    N, pitch, tw = int(round(val(d, "N"))), val(d, "pitch"), val(d, "tongue_w")
    sw, hw = pitch - tw, (N*pitch + val(d, "clr_x"))/2
    mid = [(k - N/2.0)*pitch for k in range(N + 1)]
    slits = [(x - sw/2, x + sw/2) for x in mid]
    slits[0], slits[-1] = (-hw, -hw + sw), (hw - sw, hw)
    return slits, [(slits[i][1], slits[i + 1][0]) for i in range(N)]


def tongues_free(d, s, sg):
    """Each tongue is a free beam, held only at its root (values from Params, not sketches).

    sg: +1 male (tongues at +Y), -1 female (tongues at -Y).
    """
    q = lambda a: val(d, a)
    slits, tongues = tongue_layout(d)
    hw = (q("N")*q("pitch") + q("clr_x"))/2
    fl, hh = q("floor_t"), q("tongue_hook_h")
    bot = bed_z(d, sg)
    top = bot + fl                                         # the tongue is floor_t thick
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    yr, ye = yc - q("tongue_len"), yc + q("tongue_tail")
    ys = lambda a, b: (min(sg*a, sg*b), max(sg*a, sg*b))   # Y range at the part side
    part = "male" if sg > 0 else "female"
    for k, (xa, xb) in enumerate(slits):                   # open over the full tongue length
        _empty(s, _box(xa, xb, *ys(yr, ye), bot, fl), "%s slit %d" % (part, k))
        # Hook band: no material joins two hooks, or an outer hook to the cavity wall.
        x0, x1 = max(xa, -hw), min(xb, hw)
        _empty(s, _box(x0, x1, *ys(yr, ye), fl, fl + hh), "%s hook gap %d" % (part, k))
    # Floor removed behind the tongue ends.
    _empty(s, _box(-hw, hw, *ys(ye, q("body_len")), bot, fl), "%s floor behind tongues" % part)
    if sg < 0:                                             # female: room over the thin tongues
        rise, rest = fl - top, q("rest_y")
        _empty(s, _box(-hw, hw, *ys(yr, rest - rise), top, fl), "female room over the tongues")
        # The housings rest on the floor in front of the roots and on the tongue ends.
        _full(s, _box(-hw, hw, *ys(q("lip_t"), yr - rise), bot, fl), "female floor block")
        end = q("lip_t") + q("house_l")
        assert end - rest >= 2.0, ("housing rest too short", end - rest)
        mid = yr - rise/2                                  # 45 degree lead-in at the root
        assert inside(s, V(0, sg*(mid - 0.05), fl - rise/2 - 0.05)), "female lead-in: material"
        assert not inside(s, V(0, sg*(mid + 0.05), fl - rise/2 + 0.05)), "female lead-in: void"
    hf = q("tongue_hook_flat")
    for i, (xa, xb) in enumerate(tongues):
        tag = "%s tongue %d" % (part, i)
        # Full to the tip, above the chamfers.
        _full(s, _box(xa, xb, *ys(yr, ye), bot + q("slit_chf"), top), tag)
        if sg < 0:
            _full(s, _box(xa, xb, *ys(rest, ye), top, fl), tag + " rest")
        _full(s, _box(xa, xb, *ys(yc, yc + hf), fl, fl + hh), tag + " hook")
        assert inside(s, V((xa + xb)/2, sg*(yr - 0.1), (bot + top)/2)), tag + " root"           # attached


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
    assert hh - q("clr_z") >= 0.30 - 1e-9
    # The tongue bends only up to its rest (female): cantilever loaded at the catch, delta
    # there = P/EI * integral of (L - y)^2 over the thin part.
    L = q("tongue_len")
    yr = q("lip_t") + q("house_l") + q("clr_axial") - L
    thin = L if sg > 0 else q("rest_y") + bed_z(d, sg) - yr
    strain = fl/2*(hh + 0.1)*L/((L**3 - (L - thin)**3)/3)
    print("%s tongue root strain %.4f (thin over %.1f)" % (part, strain, thin))
    assert strain <= 0.020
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


def window_z(f):
    """(low, high) Z of the latch window from the primitive Params."""
    q = lambda a: val(f, a)
    return q("hook_z0") - q("clr_mate"), body_h(f) - q("hook_inset") + 2*q("clr_mate")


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
    wz0, wz1 = window_z(f)
    wy0, wy1 = q("win_front"), y_catch + q("clr_axial")
    _full(sf, _box(x_sock, x_wall, wy1, q("sock_depth"), wz0, wz1), "wall behind the window")
    _full(sf, _box(x_sock, x_wall, 0, wy0, wz0, wz1), "wall before the window")
    _full(sf, _box(x_sock, x_wall, wy0, wy1, 0, wz0), "wall under the window")
    _full(sf, _box(x_sock, x_wall, wy0, wy1, wz1, h_female), "wall over the window")
    # The free play of the male in Z inside the socket: from its floor to its roof. At
    # both ends of it the hook keeps WIN_TOL above and below, for print tolerance.
    WIN_TOL = 0.2
    hook = sm.common(_box(x_out, tip, y_ramp, y_catch, 0, h_body))
    play = (-q("clr_mate"), h_female + q("clr_mate") - h_body)
    assert play[1] >= 0.2 - 1e-9, ("male too tall for the socket", play)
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
    _empty(sf, _box(x_sock_pos, x_out_pos, q("win_front"), y_catch + q("clr_axial"),
                    *window_z(f)), "window")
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


def tie_checks(d, s, sg):
    """Cable-tie notches, top and bottom of each relief wall: depth tie_d, tie_w long.
    The female -X wall reaches x_out_neg."""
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
    zb = bed_z(d, sg)
    if sg > 0:
        walls = ((-half_body, -half_cav), (half_cav, half_body - q("wall_step")))
        assert y0 > q("guard_y0") + q("guard_t"), "male tie notch cuts the guard"
    else:
        x_neg = -(half_body + q("clr_mate") + q("sock_wall"))
        walls = ((x_neg, -half_cav), (half_cav, half_body))
    for x0, x1 in walls:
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
    triangle, side mark_size, height mark_h, base at Y mark_y (points to the socket
    mouth)."""
    q = lambda a: val(d, a)
    part = "female"
    half_body = (q("N")*q("pitch") + q("clr_x"))/2 + q("wall_side")
    h_body = q("floor_t") + q("house_h") + q("clr_z") + q("wall_roof")
    a, h = q("mark_size"), q("mark_h")
    L = a*math.sqrt(3)/2
    xc = -(half_body + q("clr_mate") + q("sock_wall")) + q("mark_ins")
    y0, z0 = q("mark_y"), sock_top(d)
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
            -(q("body_len") + q("relief_len")), q("sock_depth"), bed_z(f, -1),
            sock_top(f) + val(f, "mark_h"))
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
    """Overhangs of s printed on its lowest face without supports: [(layer bottom Z, reach, box)] of the
    regions that go more than one layer height (45 degrees) past the layer below; sqrt(2)
    more is allowed, the diagonal where two 45 degree chamfers meet at a corner. Each layer
    is cut at its middle, as a slicer does. bridges: boxes (shapes) where the material spans
    between two sides, left out."""
    out = []
    bed = s.BoundBox.ZMin
    n = int(round((s.BoundBox.ZMax - bed)/LAYER))
    prev = layer_faces(s, bed + LAYER/2)
    for i in range(1, n):
        cur = layer_faces(s, bed + (i + 0.5)*LAYER)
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
                out.append((round(bed + i*LAYER, 2), round(reach, 3),
                            [round(v, 2) for v in (bb.XMin, bb.XMax, bb.YMin, bb.YMax)]))
        prev = cur
    return out


def bed_print_check(d, s, sg):
    """The part prints on its lowest face in 0.2 layers without supports: every horizontal
    face is on a layer, only the bridges span air, the slits stay open on the first layer.
    sg: +1 male, -1 female."""
    q = lambda a: val(d, a)
    part, bed = ("male" if sg > 0 else "female"), bed_z(d, sg)
    ys = lambda a, b: (min(sg*a, sg*b), max(sg*a, sg*b))   # Y range at the part side
    half_cav = (q("N")*q("pitch") + q("clr_x"))/2
    half_body = half_cav + q("wall_side")
    for face in s.Faces:
        b = face.BoundBox
        if b.ZLength < 1e-6:
            k = (b.ZMin - bed)/LAYER
            assert close(k, round(k)), (part, "face off the layers", b.ZMin)
    z_roof = q("floor_t") + q("house_h") + q("clr_z")
    y0 = q("body_len") + (3.2 if sg > 0 else 0.6)
    cm = q("clr_mate")
    x_out = half_body + q("blade_gap") + q("blade_t")
    x_neg, zt = -(half_body + cm + q("sock_wall")), bed + q("tie_d")
    bridges = [
        _box(-half_cav, half_cav, *ys(q("lip_t"), q("body_len")), z_roof, z_roof + LAYER),
        _box(-half_cav, half_cav, *ys(0, q("lip_t")), z_roof - q("lip_in"), z_roof - q("lip_in") + LAYER),
        _box(-half_body if sg > 0 else x_neg, half_body, *ys(y0, y0 + q("tie_w")), zt, zt + LAYER),
    ]
    if sg < 0:                                  # socket roof and latch window
        z_top, z_win = body_h(d) + cm, window_z(d)[1]
        y_win = q("root_len") + q("hook_dist") + q("clr_axial")
        bridges += [
            _box(-(half_body + cm), x_out + cm, 0, q("sock_depth"), z_top, z_top + LAYER),
            _box(x_out + cm, x_out + cm + q("sock_wall"), q("win_front"), y_win, z_win, z_win + LAYER),
        ]
    raw = unsupported(s)
    assert len(raw) >= len(bridges), (part, "unsupported() misses the bridges", raw)
    bad = unsupported(s, bridges)
    assert not bad, (part, "overhang without support", bad)
    # Slits: at least 0.8 everywhere, 1.0 or more in the middle of the first layer.
    slits, tongues = tongue_layout(d)
    yc = q("lip_t") + q("house_l") + q("clr_axial")
    yr, ye = yc - q("tongue_len"), yc + q("tongue_tail")
    c, z = q("slit_chf"), LAYER/2
    for k, (xa, xb) in enumerate(slits):
        assert xb - xa >= 0.8 - 1e-6, ("slit too narrow", k, xb - xa)
        lo = xa - (c - z if k else 0)
        hi = xb + (c - z if k < len(slits) - 1 else 0)
        assert hi - lo >= 1.0, ("first layer slit", k, hi - lo)
        _empty(s, _box(lo, hi, *ys(yr, ye), bed, bed + z), "%s first layer of slit %d" % (part, k))
    first = [xb - xa - 2*(c - z) for xa, xb in tongues]
    assert min(first) >= 0.8, ("tongue base too thin on the bed", first)
    print("%s bed print: slits %.2f (first layer %.2f inner, %.2f outer), tongue widths %s, "
          "on the bed %s" % (part, slits[1][1] - slits[1][0], slits[1][1] - slits[1][0] + 2*(c - z),
                             slits[0][1] - slits[0][0] + c - z,
                             [round(b - a, 2) for a, b in tongues], [round(v, 2) for v in first]))
    if sg < 0:
        return
    # Outer edges of the male that enter the socket.
    e, bc = 0.02, q("bed_chf")
    for x, sx in ((-half_body, 1), (x_out, -1)):
        assert not inside(s, V(x + sx*(bc/2 - e), 5.0, bc/2 - e)), ("no bed chamfer at X", x)
        assert inside(s, V(x + sx*(bc/2 + e), 5.0, bc/2 + e)), ("bed chamfer too big at X", x)
    assert not inside(s, V(0, bc/2 - e, bc/2 - e)), "no bed chamfer at the front"
    assert inside(s, V(0, bc/2 + e, bc/2 + e)), "bed chamfer too big at the front"


def detail_checks(m, f):
    """The stage-5 assertions: tie notches, female pin-1 mark, printability of both parts,
    whole bbox and mated common."""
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
        bed_print_check(d, s, sg)
    mark_checks(f, sf)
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
