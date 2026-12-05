"""Stage checks. f = female document, m = male document."""
import math

import FreeCAD as App
import Part

from .lib import edges, inside, shape, val, width_x, zmax, ymin, ymax

V = App.Vector


def close(a, b):
    return abs(a - b) < 1e-3


def stage1(f, m):
    names = {f: ["S1_F_front","S1_F_arm","S1_F_tongue","S1_F_fin"], m: ["S1_M_front","S1_M_window","S1_M_tongue"]}
    for doc, ns in names.items():
        for n in ns:
            s = doc.getObject(n); assert s is not None, n
            assert s.solve() == 0 and s.FullyConstrained, n
    # Expected widths from Params (an override of clr_x etc. must still pass).
    q = lambda a: val(f, a)
    w_body = q("N")*q("pitch") + q("clr_x") + 2*q("wall_side")
    assert close(width_x(f, "S1_F_front"), w_body)
    assert close(width_x(m, "S1_M_front"), w_body + 2*(q("clr_mate") + q("sock_wall")))
    assert close(zmax(f, "S1_F_arm"), 8.85)
    assert close(ymin(f, "S1_F_arm"), 0) and close(ymax(f, "S1_F_arm"), 17)
    assert close(ymin(m, "S1_M_window"), -0.8) and close(ymax(m, "S1_M_window"), 12.5)
    assert ymax(m, "S1_M_tongue") <= 1e-3
    # Fin ends at the socket mouth (fin_end_y); no fin beside the thumb pad
    assert close(ymin(f, "S1_F_fin"), 0) and close(ymax(f, "S1_F_fin"), val(f, "fin_end_y"))
    assert close(zmax(f, "S1_F_fin"), 7.95)
    socket_shoulder(f, m)


def socket_shoulder(f, m):
    """The socket inner loop must print floor-down: no flat overhang, slopes >= 45 deg,
    and the female fin top corners stay inside the inner profile."""
    zst = val(m, "z_sock_top")
    flat, sloped = [], []
    for e in edges(m, "S1_M_front"):
        a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
        dx, dz = abs(b.x - a.x), abs(b.z - a.z)
        if dz < 1e-6:
            if 1e-6 < a.z < zst - 1e-6 and e.Length > 1.0:
                flat.append((round(a.z, 3), round(e.Length, 3)))
        elif dx > 1e-6:
            sloped.append((dx, dz))
    assert not flat, "flat overhang in S1_M_front: %s" % flat
    assert len(sloped) == 2, "S1_M_front sloped edges: %d" % len(sloped)
    for dx, dz in sloped:
        assert dz >= dx - 1e-6, "slope below 45 deg: dx=%.3f dz=%.3f" % (dx, dz)
    inner = inner_face(m, "S1_M_front")
    fh, zat = val(f, "fin_half"), val(f, "z_arm_top")
    for x in (-fh, fh):
        assert inner.isInside(App.Vector(x, 0, zat), 1e-6, True), ("fin corner", x, zat)


def inner_face(doc, sketch):
    """Face of the inner (smaller) closed wire of a sketch."""
    ws = [Part.Wire(es) for es in Part.sortEdges(edges(doc, sketch))]
    assert all(w.isClosed() for w in ws), sketch
    return min((Part.Face(w) for w in ws), key=lambda fc: fc.Area)


# Last blocking feature of each part. Its Shape is the Body at the end of stage 2.
BLOCKING_TIP = {"female": "B2_F_fin_pad", "male": "B2_M_socket_pad"}


def blocking(doc, part):
    """Body shape at the end of stage 2 (later stages add the hook and the pad)."""
    return doc.getObject(BLOCKING_TIP[part]).Shape


def stage2(f, m):
    for d in (f, m):
        s = shape(d); assert s.isValid() and len(s.Solids) == 1
    # Bounding box of the blocking: read at the stage-2 tip, because the stage-4 arm
    # hook raises the final female ZMax to 8.85.
    W = val(f,"W_body"); bf = blocking(f, "female").BoundBox; bm = blocking(m, "male").BoundBox
    assert close(bf.XLength, W) and close(bf.YMin, 0) and close(bf.YMax, 21) and close(bf.ZMin, 0) and close(bf.ZMax, 7.95)
    assert close(bm.XLength, val(m,"W_out")) and close(bm.YMin, -21) and close(bm.YMax, 12.5)
    assert close(bm.ZMin, -1.2) and close(bm.ZMax, 9.35)
    assert inside(shape(f), V(3.5, 6.0, 7.5))            # fin, inside the socket
    assert not inside(shape(f), V(3.5, 15.0, 7.5))       # no fin beside the pad
    assert not inside(shape(f), V(3.5, 15.0, 6.5))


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


def stage3(f, m):
    sf, sm = shape(f), shape(m)
    for s in (sf, sm): assert s.isValid() and len(s.Solids) == 1
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        for h in housings(d, sg):
            assert s.common(h).Volume < 1e-6
        for h in housings(d, sg, dy=-0.3):          # into the lip
            assert s.common(h).Volume > 0.01
    assert sf.common(sm).Volume < 1e-6              # mated, no interference
    for i in range(-32, 33):                        # Review Focus 5
        flipped = sf.copy(); flipped.rotate(V(0,0,4), V(0,1,0), 180); flipped.translate(V(0,0,i*0.25))
        assert flipped.common(sm).Volume > 1.0, i
    for pin in (5.5, 6.0, 6.5):                     # Review Focus 2
        lip, ax = val(f,"lip_t"), val(f,"clr_axial")
        assert pin - lip <= val(m,"sock_depth") - 3.0
        assert pin - 2*lip - 3*ax >= 3.0


def stage4(f, m):
    stage3(f, m)
    sf, sm = shape(f), shape(m)
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        for dz in (0.0, val(d,"clr_z")):                     # Review Focus 3
            for h in housings(d, sg, dy=0.6, dz=dz):
                assert s.common(h).Volume > 0.01
    pulled = sf.copy(); pulled.translate(V(0,0.1,0)); assert pulled.common(sm).Volume < 1e-6
    pulled = sf.copy(); pulled.translate(V(0,0.5,0)); assert pulled.common(sm).Volume > 0.05
    p = lambda a: val(f, a)
    assert p("tongue_hook_h") - p("clr_z") >= 0.35 - 1e-9
    assert 1.5*p("arm_t")*p("hook_h")/p("hook_dist")**2 <= 0.020
    assert 1.5*1.0*(p("tongue_hook_h")+0.1)/p("tongue_len")**2 <= 0.020
    assert p("z_arm_top") + p("hook_h") - p("z_sock_top") >= 0.7 - 1e-9
    wire_gap = (p("house_h") - p("wire_od"))/2              # Review Focus 4
    assert p("tongue_hook_h") <= wire_gap + 1e-9
    print("max wire OD without hook contact:", p("house_h") - 2*p("tongue_hook_h"))
    assert close(shape(f).BoundBox.ZMax, 8.85)
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        tongues_free(d, s, sg)
    window_open(m, sm)
    root_fillet(f, sf)
    fins_end(f, sf)
    ramp_probes(f, m, sf, sm)
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        raked_catch(d, s, sg)
        for dz in (0.0, val(d,"clr_z")):                     # seated housing, floor and roof
            for i, h in enumerate(housings(d, sg, dz=dz)):
                v = s.common(h).Volume
                assert v < 1e-6, "seated housing %d dz=%.2f interferes: %.6f" % (i, dz, v)


def fins_end(f, sf):
    """No female material beside the thumb pad: the fins end at fin_end_y."""
    q = lambda a: val(f, a)
    x0, x1 = q("arm_w")/2 + 0.01, q("fin_half")
    y0, y1 = q("fin_end_y") + 0.01, q("body_len")
    z0, z1 = q("H_body") + 0.01, q("z_arm_top") + q("pad_h")
    for sx in (-1, 1):
        a, b = sorted((sx*x0, sx*x1))
        _empty(sf, _box(a, b, y0, y1, z0, z1), "fin beside the pad (x sign %d)" % sx)


def raked_catch(d, s, sg):
    """The tongue catch face leans tongue_rake: its top is d = tongue_hook_h*tan(rake) nearer
    the housing than its foot. d is computed here in Python, not read from the sheet."""
    q = lambda a: val(d, a)
    N, pitch = int(round(q("N"))), q("pitch")
    fl, hh, yc = q("floor_t"), q("tongue_hook_h"), q("y_t_catch")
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


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _empty(s, box, what):
    v = s.common(box).Volume
    assert v < 1e-6, "%s not empty: %.6f" % (what, v)


def _full(s, box, what):
    v, full = s.common(box).Volume, box.Volume
    assert abs(v - full) < 1e-4, "%s not solid: %.6f of %.6f" % (what, v, full)


def tongues_free(d, s, sg):
    """Each tongue is a free beam, held only at its root (values from Params, not sketches).

    sg: +1 female (tongues at +Y), -1 male (tongues at -Y).
    """
    q = lambda a: val(d, a)
    N, pitch, tw = int(round(q("N"))), q("pitch"), q("tongue_w")
    sw, hw = pitch - tw, q("W_cav")/2
    fl, hh = q("floor_t"), q("tongue_hook_h")
    yr, ye, yc = q("y_t_root"), q("y_t_end"), q("y_t_catch")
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
    if sg < 0 and not has_tongue_rib(d):                   # male: recess under the tongues
        _empty(s, _box(-hw, hw, *ys(yr, q("body_len")), q("z_out_bot"), 0), "male recess")
    elif sg < 0:
        # Stage 5: empty except the tongue rib (Y t_rib_y..+rib_t, |X| <= W_cav/2 - rib_gap).
        zb, r0, r1 = q("z_out_bot"), q("t_rib_y"), q("t_rib_y") + q("rib_t")
        _empty(s, _box(-hw, hw, *ys(yr, r0), zb, 0), "male recess (front of rib)")
        _empty(s, _box(-hw, hw, *ys(r1, q("body_len")), zb, 0), "male recess (behind rib)")
        xr = hw - q("rib_gap")
        for sx in (-1, 1):
            a, b = sorted((sx*xr, sx*hw))
            _empty(s, _box(a, b, *ys(r0, r1), zb, 0), "male recess beside the rib (x sign %d)" % sx)
    nl, nh, hf = q("nail_l"), q("nail_h"), q("tongue_hook_flat")
    cb = bed_cb(d, sg)
    for i in range(N):
        xc = (i - (N - 1)/2.0)*pitch
        tag = "%s tongue %d" % (part, i)
        # Beam. A bed chamfer cb (female tongues stand on the bed) removes a 45 deg band
        # of cb along the bottom edges: full above Z cb, full core below it.
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yr, ye - nl), cb, fl), tag)
        if cb > 0:
            _full(s, _box(xc - tw/2 + cb, xc + tw/2 - cb, *ys(yr, ye - nl - cb), 0, cb), tag + " core")
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yc, yc + hf), fl, fl + hh), tag + " hook")
        _empty(s, _box(xc - tw/2, xc + tw/2, *ys(ye - nl, ye), 0, nh), tag + " nail step")
        assert inside(s, V(xc, sg*(yr - 0.1), fl/2)), tag + " root"                    # attached


TONGUE_RIB = "D5_M_tongue_rib_pad"


def has_tongue_rib(d):
    """The male tongue rib feature exists (stage 5)."""
    return any(o.Name == TONGUE_RIB for o in d.Objects)


def bed_cb(d, sg):
    """Bed chamfer size at the tongue bottoms: the female tongues stand on the bed
    (Z = 0); the male tongues do not (bed at z_out_bot). 0 before stage 5."""
    has = any(o.TypeId == "PartDesign::Chamfer" for o in d.Objects)
    return val(d, "chamfer_bed") if (has and sg > 0) else 0.0


def _slope_probes(s, a, b, tag, x=0.0):
    """Probes 0.05 on each side of the sloped YZ edge a -> b (material on the right side,
    seen from a to b, when the edge runs with the material below it)."""
    (ya, za), (yb, zb) = a, b
    L = math.hypot(yb - ya, zb - za)
    ny, nz = -(zb - za)/L, (yb - ya)/L          # left normal of a -> b
    if nz < 0:                                   # make it point up (out of the material)
        ny, nz = -ny, -nz
    ym, zm = (ya + yb)/2, (za + zb)/2
    assert inside(s, V(x, ym - 0.05*ny, zm - 0.05*nz)), tag + ": no material under the slope"
    assert not inside(s, V(x, ym + 0.05*ny, zm + 0.05*nz)), tag + ": material above the slope"


def ramp_probes(f, m, sf, sm):
    """Step 0c: probes 0.05 on each side of the arm hook ramp and of tongue 0 ramp."""
    q = lambda a: val(f, a)
    yc, zt = q("y_arm_catch"), q("z_arm_top")
    _slope_probes(sf, (yc - q("hook_flat") - q("hook_ramp"), zt), (yc - q("hook_flat"), zt + q("hook_h")),
                  "arm hook ramp")
    for d, s, sg in ((f, sf, 1), (m, sm, -1)):
        q = lambda a: val(d, a)
        N, fl, hh = int(round(q("N"))), q("floor_t"), q("tongue_hook_h")
        y0 = q("y_t_catch") + q("tongue_hook_flat")
        xc = (0 - (N - 1)/2.0)*q("pitch")
        _slope_probes(s, (sg*y0, fl + hh), (sg*(y0 + q("tongue_ramp")), fl),
                      "%s tongue 0 ramp" % ("female" if sg > 0 else "male"), x=xc)


def window_open(m, sm):
    q = lambda a: val(m, a)
    hw = (q("arm_w") + q("win_extra"))/2
    _empty(sm, _box(-hw, hw, q("win_front"), q("win_rear"), q("z_sock_top"), q("z_out_top")), "window")


def root_fillet(f, sf):
    """Concave fillet (radius root_fillet) under the arm root, Y root_len, Z z_arm_bot."""
    q = lambda a: val(f, a)
    r, yr, zb = q("root_fillet"), q("root_len"), q("z_arm_bot")
    yc, zc, u = yr + r, zb - r, 2**-0.5
    assert inside(sf, V(0, yr + 0.05, zb - 0.05)), "root fillet: corner"
    assert inside(sf, V(0, yc - (r + 0.05)*u, zc + (r + 0.05)*u)), "root fillet: outside arc"
    assert not inside(sf, V(0, yc - (r - 0.05)*u, zc + (r - 0.05)*u)), "root fillet: inside arc"


def stage5(f, m):
    from . import run          # here, not at the top: run imports checks
    stage4(f, m)
    sf, sm = shape(f), shape(m)
    assert close(shape(m).BoundBox.ZMax, 9.35 + 0.4)
    assert inside(shape(f), V(0, 16.7, 6.0))           # arm rib present
    assert inside(shape(m), V(0, -15.6, -0.6))         # tongue rib present
    assert not inside(shape(m), V(val(m,"W_cav")/2 - 0.2, -15.6, -0.6))   # gap rib to wall
    for clr in (0.15, 0.35):                           # Review Focus 1
        f2, m2 = run.main(stage=4, n=int(val(f,"N")), overrides={"clr_x":clr}, save=False,
                          suffix="_chk")   # clr_z stays 0.25; "_chk": the caller may be a "_tmp" run
        for d in (f2, m2):
            App.closeDocument(d.Name)
    whole_bbox(f, sf, "female")
    whole_bbox(m, sm, "male")
    for d in (f, m):
        sketches_constrained(d, "D5_")
    for d, s, sg in ((f, sf, 1), (m, sm, -1)):
        tie_notches(d, s, sg)
        pin_mark(d, s, sg)
        bed_chamfer(d, s, sg, allowed=([tongue_rib_box(d)] if sg < 0 else []) + rear_strip_ends(d, sg))
        rear_strip_footprint(d, s, sg)
    arm_rib(f, sf)
    tongue_rib(m, sm)
    for d, s, zb in ((f, sf, 0.0), (m, sm, val(m, "z_out_bot"))):
        printable(s, zb, d.Name)


# --- stage 5 helpers --------------------------------------------------------------

def sketches_constrained(d, pre):
    """Every sketch whose name contains pre solves and is fully constrained."""
    sks = [o for o in d.Objects if o.TypeId == "Sketcher::SketchObject" and pre in o.Name]
    assert sks, "%s: no %s sketches" % (d.Name, pre)
    for sk in sks:
        assert sk.solve() == 0 and sk.FullyConstrained, "%s: %s not fully constrained" % (d.Name, sk.Name)
    return [sk.Name for sk in sks]


def whole_bbox(d, s, part):
    """Whole-body bounding box (Step 0b: the stage-2 tip bbox no longer covers the
    final body). Values from Params."""
    q = lambda a: val(d, a)
    bb = s.BoundBox
    y_rear = q("body_len") + q("relief_len")
    if part == "female":
        exp = (q("W_body"), 0.0, y_rear, 0.0, q("z_arm_top") + q("hook_h"))
    elif part == "coupon":             # female body only: the mark is the highest point
        exp = (q("W_body"), 0.0, y_rear, 0.0, q("H_body") + q("mark_h"))
    else:
        exp = (q("W_out"), -y_rear, q("sock_depth"), q("z_out_bot"), q("z_out_top") + q("mark_h"))
    got = (bb.XLength, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)
    assert all(close(a, b) for a, b in zip(got, exp)), "%s bbox %s != %s" % (part, got, exp)
    assert close(bb.XMin, -bb.XMax), "%s bbox not centered in X" % part


def tie_notches(d, s, sg):
    """Cable-tie notches, top and bottom of each relief wall, depth tie_d, Y tie_y0..+tie_w."""
    q = lambda a: val(d, a)
    x0, x1 = q("W_cav")/2, q("W_body")/2
    y0, y1 = q("tie_y0"), q("tie_y0") + q("tie_w")
    ya, yb = (y0, y1) if sg > 0 else (-y1, -y0)
    zb = 0.0 if sg > 0 else q("z_out_bot")
    zt, td = q("H_body"), q("tie_d")
    part = "female" if sg > 0 else "male"
    for sx in (-1, 1):
        a, b = sorted((sx*x0, sx*x1))
        xm, ym = sx*(x0 + x1)/2, (ya + yb)/2
        for lo, hi, where in ((zb, zb + td, "bottom"), (zt - td, zt, "top")):
            _empty(s, _box(a, b, ya, yb, lo, hi), "%s tie notch %s x%+d" % (part, where, sx))
        assert inside(s, V(xm, ym, zb + td + 0.05)), "%s tie notch bottom too deep" % part
        assert inside(s, V(xm, ym, zt - td - 0.05)), "%s tie notch top too deep" % part
        for y in (ya - 0.05 - q("chamfer_bed"), yb + 0.05 + q("chamfer_bed")):  # wall beside it
            if (q("body_len") < abs(y) < q("body_len") + q("relief_len")):
                assert inside(s, V(xm, y, zt - td/2)), "%s tie notch too long" % part


def pin_mark(d, s, sg):
    """Pin-1 mark: equilateral triangle, side mark_size, height mark_h, on the top
    (female: body top; male: socket roof). Female apex at mark_yf (points to -Y, to the
    male); male base at mark_ym, apex at +Y (points to the socket mouth)."""
    q = lambda a: val(d, a)
    a, h = q("mark_size"), q("mark_h")
    L = a*math.sqrt(3)/2
    assert close(L, q("mark_len")), (L, q("mark_len"))
    if sg > 0:
        xc, y0, z0 = q("mark_xf"), q("mark_yf"), q("H_body")
        apex, base = y0, y0 + L
    else:
        xc, y0, z0 = q("mark_xm"), q("mark_ym"), q("z_out_top")
        apex, base = y0 + L, y0
    part = "female" if sg > 0 else "male"
    box = _box(xc - a/2, xc + a/2, y0, y0 + L, z0, z0 + h)
    v, exp = s.common(box).Volume, math.sqrt(3)/4*a*a*h
    assert abs(v - exp) < 1e-4, "%s mark volume %.5f != %.5f" % (part, v, exp)
    yc = apex + (base - apex)*2/3                        # centroid
    assert inside(s, V(xc, yc, z0 + h/2)), "%s mark: centroid" % part
    assert not inside(s, V(xc, yc, z0 + h + 0.05)), "%s mark: too high" % part
    yn = apex + (base - apex)*0.1                        # near the apex: narrow
    for sx in (-1, 1):
        assert not inside(s, V(xc + sx*(a/2 - 0.1), yn, z0 + h/2)), "%s mark: apex side" % part
        yb = apex + (base - apex)*0.97                   # near the base: wide
        assert inside(s, V(xc + sx*(a/2 - 0.1), yb, z0 + h/2)), "%s mark: base side" % part


# Thinnest breakaway rib: wider than one 0.4 nozzle line, so the slicer keeps it.
MIN_RIB_T = 0.5


def tongue_rib_box(m):
    q = lambda a: val(m, a)
    xr = q("W_cav")/2 - q("rib_gap")
    return _box(-xr, xr, -(q("t_rib_y") + q("rib_t")), -q("t_rib_y"), q("z_out_bot"), 0.0)


def arm_rib(f, sf):
    """Arm rib: X +-arm_w/2, Y arm_rib_y..+rib_t, Z H_body..z_arm_bot; it joins the arm end."""
    q = lambda a: val(f, a)
    assert q("rib_t") >= MIN_RIB_T - 1e-9, "rib_t %.2f: a one-line rib can be dropped" % q("rib_t")
    y0, y1 = q("arm_rib_y"), q("arm_rib_y") + q("rib_t")
    hw, zb, zt = q("arm_w")/2, q("H_body"), q("z_arm_bot")
    _full(sf, _box(-hw, hw, y0, y1, zb, zt), "arm rib")
    zm = (zb + zt)/2
    assert not inside(sf, V(0, y0 - 0.05, zm)), "arm rib: material in front"
    assert not inside(sf, V(0, y1 + 0.05, zm)), "arm rib: material behind"
    assert not inside(sf, V(hw + 0.05, (y0 + y1)/2, zm)), "arm rib: too wide"
    assert y1 <= q("y_arm_end") + 1e-9, "arm rib behind the arm end"


def tongue_rib(m, sm):
    """Male tongue rib: full box, touches each tongue from below, void in front and behind."""
    q = lambda a: val(m, a)
    assert q("rib_t") >= MIN_RIB_T - 1e-9, "rib_t %.2f: a one-line rib can be dropped" % q("rib_t")
    _full(sm, tongue_rib_box(m), "tongue rib")
    y0, y1 = -(q("t_rib_y") + q("rib_t")), -q("t_rib_y")
    ym, zm = (y0 + y1)/2, q("z_out_bot")/2
    assert not inside(sm, V(0, y0 - 0.05, zm)), "tongue rib: material behind"
    assert not inside(sm, V(0, y1 + 0.05, zm)), "tongue rib: material in front"
    N, p, tw = int(round(q("N"))), q("pitch"), q("tongue_w")
    for i in range(N):
        xc = (i - (N - 1)/2.0)*p
        assert inside(sm, V(xc, ym, 0.05)) and inside(sm, V(xc, ym, -0.05)), "tongue rib: tongue %d" % i
    # The rib is in front of the nail step; with rib_t = 0.5 its rear face is flush with
    # the nail step front (Y -(y_t_end - nail_l)), so it may touch but not enter it.
    assert -(q("y_t_end") - q("nail_l")) <= y0 + 1e-9, "tongue rib enters the nail step"


def _nz(face):
    u0, u1, v0, v1 = face.ParameterRange
    return face.normalAt((u0 + u1)/2, (v0 + v1)/2).z


def _bb_has(bb, p, tol=1e-4):
    """p in the bounding box bb, faces included (tolerance tol)."""
    return (bb.XMin - tol <= p.x <= bb.XMax + tol and bb.YMin - tol <= p.y <= bb.YMax + tol
            and bb.ZMin - tol <= p.z <= bb.ZMax + tol)


def rear_strip_ends(d, sg):
    """Boxes around the two Y-end bed edges (notch side Y tie_y0 + tie_w and rear end
    Y body_len + relief_len, mirrored on the male) of the relief-wall strips behind the
    bottom tie notches. The build leaves these edges unchamfered so that the strip keeps
    its full length on the bed (no small free foot)."""
    q = lambda a: val(d, a)
    zb = 0.0 if sg > 0 else q("z_out_bot")
    x0, x1 = q("W_cav")/2, q("W_body")/2
    out = []
    for y in (sg*(q("tie_y0") + q("tie_w")), sg*(q("body_len") + q("relief_len"))):
        out += [_box(a - 1e-3, b + 1e-3, y - 1e-3, y + 1e-3, zb - 1e-3, zb + 1e-3)
                for a, b in ((x0, x1), (-x1, -x0))]
    return out


# Minimum bed footprint (X, Y) of each relief-wall strip behind a bottom tie notch.
MIN_STRIP = (0.6, 0.8)


def rear_strip_footprint(d, s, sg, name=""):
    """The bed face of each strip behind a bottom tie notch (X W_cav/2..W_body/2,
    Y tie_y0 + tie_w..body_len + relief_len, mirrored on the male, at the bed Z) is one
    face at least MIN_STRIP in X and Y."""
    q = lambda a: val(d, a)
    zb = 0.0 if sg > 0 else q("z_out_bot")
    x0, x1 = q("W_cav")/2, q("W_body")/2
    ya, yb = sorted((sg*(q("tie_y0") + q("tie_w")), sg*(q("body_len") + q("relief_len"))))
    part = name or ("female" if sg > 0 else "male")
    for sx in (-1, 1):
        a, b = sorted((sx*x0, sx*x1))
        fs = [fc for fc in s.Faces if close(fc.BoundBox.ZMin, zb) and close(fc.BoundBox.ZMax, zb)
              and a - 1e-6 <= fc.BoundBox.Center.x <= b + 1e-6 and ya - 1e-6 <= fc.BoundBox.Center.y <= yb + 1e-6]
        assert len(fs) == 1, "%s rear strip x%+d: %d bed faces" % (part, sx, len(fs))
        bb = fs[0].BoundBox
        assert bb.XLength >= MIN_STRIP[0] - 1e-3 and bb.YLength >= MIN_STRIP[1] - 1e-3, \
            "%s rear strip x%+d bed footprint %.3f x %.3f < %.1f x %.1f" % (
                part, sx, bb.XLength, bb.YLength, MIN_STRIP[0], MIN_STRIP[1])


def bed_chamfer(d, s, sg, allowed=()):
    """Bed chamfer: every edge of the bed face is chamfered (the other face at the edge
    slopes 45 deg down), except edges inside an allowed box (the tongue rib, the rear
    ends of the strips behind the tie notches); those are printed.
    Also probes at the outer edge and (female) at a slit edge."""
    q = lambda a: val(d, a)
    zb = 0.0 if sg > 0 else q("z_out_bot")
    cb = q("chamfer_bed")
    part = "female" if sg > 0 else "male"
    bed = [fc for fc in s.Faces if close(fc.BoundBox.ZMin, zb) and close(fc.BoundBox.ZMax, zb)]
    assert bed, "%s: no bed face" % part
    bad, skipped = [], []
    for fc in bed:
        for e in fc.Edges:
            c = e.BoundBox.Center
            if any(_bb_has(b.BoundBox, c) for b in allowed):
                skipped.append((round(c.x, 2), round(c.y, 2), round(e.Length, 2)))
                continue
            others = [g for g in s.ancestorsOfType(e, Part.Face) if not g.isSame(fc)]
            ok = False
            for g in others:
                n = g.normalAt(*g.Surface.parameter(e.valueAt((e.FirstParameter + e.LastParameter)/2)))
                if abs(n.z + 2**-0.5) < 1e-3:
                    ok = True
            if not ok:
                c = e.BoundBox.Center
                bad.append((round(c.x, 3), round(c.y, 3), round(e.Length, 3)))
    assert not bad, "%s bed edges without chamfer: %s" % (part, bad)
    print("%s %s bed chamfer: %d bed edges not checked (rib / strip rear ends; center x, y, length): %s"
          % (d.Name, part, len(skipped), sorted(skipped)))
    # Point probes: 45 deg x cb chamfer at the outer side edge.
    xo = (q("W_body") if sg > 0 else q("W_out"))/2
    y = 8.0 if sg > 0 else 6.0
    assert not inside(s, V(xo - 0.05, y, zb + 0.05)), "%s outer edge not chamfered" % part
    assert inside(s, V(xo - 0.05, y, zb + cb + 0.1)), "%s outer edge chamfer too big" % part
    if sg > 0:                                           # slit edge (tongue 0, -X side)
        N, p, tw = int(round(q("N"))), q("pitch"), q("tongue_w")
        x = (0 - (N - 1)/2.0)*p - tw/2
        assert not inside(s, V(x + 0.05, 10.0, 0.05)), "female slit edge not chamfered"
        assert inside(s, V(x + 0.05, 10.0, cb + 0.1)), "female slit edge chamfer too big"


def islands(s, zb):
    """Material that starts in mid-air: at each Z where a down face starts, a connected
    piece of the 0.05 layer above that has no material directly under it (0.05 below)."""
    bb = s.BoundBox
    levels = sorted({round(fc.BoundBox.ZMin, 4) for fc in s.Faces
                     if fc.BoundBox.ZMin > zb + 1e-4 and _nz(fc) < -0.01})
    big = lambda z0, z1: _box(bb.XMin - 1, bb.XMax + 1, bb.YMin - 1, bb.YMax + 1, z0, z1)
    out = []
    for z in levels:
        above = s.common(big(z, z + 0.05))
        below = s.common(big(z - 0.05, z))
        below.translate(V(0, 0, 0.05))
        for sol in above.Solids:
            if sol.common(below).Volume < 1e-7:
                b = sol.BoundBox
                out.append((z, round(b.XMin, 2), round(b.XMax, 2), round(b.YMin, 2), round(b.YMax, 2)))
    return out


def _edge_supported(s, fc, e):
    """A free-standing edge of a horizontal down face fc is supported when material goes
    down from it: a wall under the edge (probe 0.02 outside the face and 0.02 below it),
    or a sloped down face (chamfer, fillet, 45 deg shoulder) that continues from it."""
    p = e.valueAt((e.FirstParameter + e.LastParameter)/2)
    t = e.tangentAt((e.FirstParameter + e.LastParameter)/2)
    n = V(-t.y, t.x, 0)
    if n.Length < 1e-9:
        return False
    n.normalize()
    if fc.distToShape(Part.Vertex(p - n*0.01))[0] > 1e-6:     # n must point out of fc
        n = -n
    if inside(s, p + n*0.02 + V(0, 0, -0.02)):
        return True
    for g in s.ancestorsOfType(e, Part.Face):
        # A down face that goes on below the edge (a tangent fillet has nz = -1 at the
        # edge itself, so test the face, not the edge point).
        if not g.isSame(fc) and g.BoundBox.ZMin < p.z - 1e-4 and _nz(g) < -0.01:
            return True
    return False


def classify_flat(s, fc):
    """Horizontal down face -> (kind, span, free). kind:
    bridge: supported edges at two or more positions along X (or Y); span = the largest
      gap between them (the shorter direction is used); free = how far the face goes on
      past the outermost support in that direction (a cantilever end);
    cantilever: supported on one side only; span = free = farthest vertex from a support;
    float: no supported edge."""
    sup = [e for e in fc.Edges if _edge_supported(s, fc, e)]
    if not sup:
        return "float", 0.0, 0.0
    bb = fc.BoundBox
    best = None
    for ax, lo, hi in (("x", bb.XMin, bb.XMax), ("y", bb.YMin, bb.YMax)):
        lv = set()
        for e in sup:
            eb = e.BoundBox
            a0, a1 = (eb.XMin, eb.XMax) if ax == "x" else (eb.YMin, eb.YMax)
            if abs(a1 - a0) < 1e-6:
                lv.add(round(a0, 4))
        lv = sorted(lv)
        if len(lv) >= 2:
            span = max(b - a for a, b in zip(lv, lv[1:]))
            free = max(lv[0] - lo, hi - lv[-1])
            if best is None or span < best[1]:
                best = ("bridge", span, free)
    if best:
        return best
    sc = Part.Compound(sup)
    d = max(sc.distToShape(Part.Vertex(v.Point))[0] for v in fc.Vertexes)
    return "cantilever", d, d


# Longest horizontal cantilever (one supported side) accepted on a printed body. The
# free beams (arm, male tongues) need their ribs to become bridges.
MAX_CANTILEVER = 1.0


def printable(s, zb, name, verbose=True):
    """One valid solid, floor on the bed (ZMin = zb), nothing starts in mid-air, no down
    face flatter than 45 deg except horizontal bridges and cantilevers (listed).
    Returns the horizontal-face rows (z, kind, span, area, bbox)."""
    assert s.isValid() and len(s.Solids) == 1, "%s: not one valid solid" % name
    assert close(s.BoundBox.ZMin, zb), "%s: ZMin %.3f != bed %.3f" % (name, s.BoundBox.ZMin, zb)
    isl = islands(s, zb)
    assert not isl, "%s: floating material %s" % (name, isl)
    rows, steep = [], []
    for fc in s.Faces:
        bb = fc.BoundBox
        if bb.ZMax <= zb + 1e-6 or fc.Area < 1e-6:
            continue
        nz = _nz(fc)
        if nz < -0.999:
            kind, span, free = classify_flat(s, fc)
            rows.append((round(bb.ZMin, 3), kind, round(span, 3), round(free, 3), round(fc.Area, 3),
                         (round(bb.XMin, 2), round(bb.XMax, 2), round(bb.YMin, 2), round(bb.YMax, 2))))
        elif nz < -2**-0.5 - 1e-3:
            steep.append((round(bb.ZMin, 3), round(nz, 3), round(fc.Area, 3)))
    rows.sort()
    assert not steep, "%s: down faces flatter than 45 deg: %s" % (name, steep)
    fl = [r for r in rows if r[1] == "float"]
    assert not fl, "%s: faces that start in mid-air: %s" % (name, fl)
    cl = [r for r in rows if r[3] > MAX_CANTILEVER]
    assert not cl, "%s: cantilevers longer than %.1f: %s" % (name, MAX_CANTILEVER, cl)
    if verbose:
        print("%s: horizontal down faces above the bed: %d" % (name, len(rows)))
        for r in rows:
            print("  z %.3f %-10s span %.3f free %.3f area %.3f bbox %s" % r)
    return rows


def coupon(doc):
    """Tolerance coupon document: three female bodies (no arm, no fins), N=5,
    clr_x 0.15 / 0.25 / 0.35 with 1 / 2 / 3 ID notches, laid out apart in X."""
    from . import coupon as cp
    from .lib import context
    boxes = []
    for clr in cp.CLEARANCES:
        with context(cp.sheet_name(clr), cp.prefix(clr)):
            body = doc.getObject(cp.prefix(clr) + "Body")
            assert body is not None, clr
            q = lambda a: val(doc, a)
            assert int(round(q("N"))) == 5 and close(q("clr_x"), clr) and close(q("clr_z"), 0.25), clr
            g = body.Shape
            assert g.isValid() and len(g.Solids) == 1, "coupon %.2f: not one valid solid" % clr
            boxes.append(g.BoundBox)
            s = g.copy(); s.Placement = App.Placement()          # local frame
            name = "coupon %.2f" % clr
            whole_bbox(doc, s, "coupon")
            assert close(q("W_cav"), 5*q("pitch") + clr), name
            for h in housings(doc, 1):                           # seated: free
                assert s.common(h).Volume < 1e-6, name + ": seated housing interferes"
            for h in housings(doc, 1, dy=-0.3):                  # into the lip
                assert s.common(h).Volume > 0.01, name + ": lip"
            for dz in (0.0, q("clr_z")):                         # pulled 0.6: held
                for h in housings(doc, 1, dy=0.6, dz=dz):
                    assert s.common(h).Volume > 0.01, name + ": tongue hook"
            tongues_free(doc, s, 1)
            raked_catch(doc, s, 1)
            tie_notches(doc, s, 1)
            pin_mark(doc, s, 1)
            bed_chamfer(doc, s, 1, allowed=rear_strip_ends(doc, 1))
            rear_strip_footprint(doc, s, 1, name)
            # No arm, root block or fin: nothing above the body top except the mark.
            hb, yr = q("H_body"), q("body_len") + q("relief_len")
            for x0, x1 in ((-q("W_body")/2, q("mark_xf") - q("mark_size")/2),
                           (q("mark_xf") + q("mark_size")/2, q("W_body")/2)):
                _empty(s, _box(x0, x1, 0, yr, hb + 0.01, hb + q("z_arm_top")), name + " above the top")
            id_notches(doc, s, cp.NOTCHES[clr], name)
            printable(s, 0.0, name)
    with context(cp.sheet_name(cp.CLEARANCES[0])):
        gap = val(doc, "cpn_gap")
    for pre in ("D5_", "K5_"):
        sketches_constrained(doc, pre)
    for a, b in zip(boxes, boxes[1:]):                          # laid out apart, in X order
        assert b.XMin - a.XMax >= gap - 0.5, "coupons too close: %.3f" % (b.XMin - a.XMax)
    print("coupon: %d bodies, X %s" % (len(boxes), [(round(b.XMin, 2), round(b.XMax, 2)) for b in boxes]))


def id_notches(d, s, k, name):
    """k ID notches on the +X wall top (1, 2, 3 for clr 0.15, 0.25, 0.35); no 4th."""
    q = lambda a: val(d, a)
    xo, nd, hb = q("W_body")/2, q("cpn_notch_d"), q("H_body")
    for j in range(3):
        y0 = q("cpn_notch_y0") + j*q("cpn_notch_step")
        box = _box(xo - nd, xo, y0, y0 + q("cpn_notch_w"), hb - nd, hb)
        if j < k:
            _empty(s, box, "%s notch %d" % (name, j))
        else:
            _full(s, box, "%s no notch %d" % (name, j))
    assert inside(s, V(xo - nd/2, q("cpn_notch_y0") + q("cpn_notch_w")/2, hb - nd - 0.05)), name + ": notch too deep"


def latch(f, m):
    """Latch coupon: female stage 5 (N=4), male stage 5 cut at Y < -latch_cut."""
    sf, sm = shape(f), shape(m)
    for s, name in ((sf, "latch female"), (sm, "latch male")):
        assert s.isValid() and len(s.Solids) == 1, name + ": not one valid solid"
    assert int(round(val(f, "N"))) == 4 and int(round(val(m, "N"))) == 4
    cut = val(m, "latch_cut")
    assert close(sm.BoundBox.YMin, -cut), "latch male YMin %.3f" % sm.BoundBox.YMin
    assert close(sm.BoundBox.YMax, val(m, "sock_depth"))
    whole_bbox(f, sf, "female")
    assert sf.common(sm).Volume < 1e-6, "latch coupon: mated interference"
    pulled = sf.copy(); pulled.translate(V(0, 0.5, 0))
    v5 = pulled.common(sm).Volume
    assert v5 > 0.05, "latch coupon: pulled 0.5 does not interfere: %.4f" % v5
    pulled = sf.copy(); pulled.translate(V(0, 0.1, 0))
    assert pulled.common(sm).Volume < 1e-6, "latch coupon: pulled 0.1 interferes"
    arm_rib(f, sf)
    window_open(m, sm)
    for d, pre in ((f, "D5_"), (m, "D5_"), (m, "K5_")):
        sketches_constrained(d, pre)
    rear_strip_footprint(f, sf, 1, "latch female")
    printable(sf, 0.0, "latch female")
    printable(sm, val(m, "z_out_bot"), "latch male")
    print("latch coupon: mated common 0, pulled 0.5 common %.3f" % v5)


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4, 5: stage5}
