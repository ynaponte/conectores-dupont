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
    N = val(f, "N")
    assert close(width_x(f, "S1_F_front"), N*2.54 + 0.20 + 2.4)
    assert close(width_x(m, "S1_M_front"), N*2.54 + 0.20 + 2.4 + 2.8)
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
    if sg < 0:                                             # male: recess under the tongues
        _empty(s, _box(-hw, hw, *ys(yr, q("body_len")), q("z_out_bot"), 0), "male recess")
    nl, nh, hf = q("nail_l"), q("nail_h"), q("tongue_hook_flat")
    for i in range(N):
        xc = (i - (N - 1)/2.0)*pitch
        tag = "%s tongue %d" % (part, i)
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yr, ye - nl), 0, fl), tag)              # beam
        _full(s, _box(xc - tw/2, xc + tw/2, *ys(yc, yc + hf), fl, fl + hh), tag + " hook")
        _empty(s, _box(xc - tw/2, xc + tw/2, *ys(ye - nl, ye), 0, nh), tag + " nail step")
        assert inside(s, V(xc, sg*(yr - 0.1), fl/2)), tag + " root"                    # attached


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


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4}
