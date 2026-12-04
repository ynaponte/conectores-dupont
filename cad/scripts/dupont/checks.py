"""Stage checks. f = female document, m = male document."""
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
    # Stepped fin (lowered behind the socket mouth, under the thumb pad)
    assert close(ymin(f, "S1_F_fin"), 0) and close(ymax(f, "S1_F_fin"), 17)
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


def stage2(f, m):
    for d in (f, m):
        s = shape(d); assert s.isValid() and len(s.Solids) == 1
    W = val(f,"W_body"); bf = shape(f).BoundBox; bm = shape(m).BoundBox
    assert close(bf.XLength, W) and close(bf.YMin, 0) and close(bf.YMax, 21) and close(bf.ZMin, 0) and close(bf.ZMax, 7.95)
    assert close(bm.XLength, val(m,"W_out")) and close(bm.YMin, -21) and close(bm.YMax, 12.5)
    assert close(bm.ZMin, -1.2) and close(bm.ZMax, 9.35)
    assert inside(shape(f), V(3.5, 6.0, 7.5))            # fin, inside the socket
    assert not inside(shape(f), V(3.5, 15.0, 7.5))       # fin lowered at the pad
    assert inside(shape(f), V(3.5, 15.0, 6.5))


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


STAGES = {1: stage1, 2: stage2, 3: stage3}
