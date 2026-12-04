"""Stage checks. f = female document, m = male document."""
import FreeCAD as App
import Part

from .lib import edges, val, width_x, zmax, ymin, ymax


def close(a, b):
    return abs(a - b) < 1e-3


def stage1(f, m):
    names = {f: ["S1_F_front","S1_F_arm","S1_F_tongue"], m: ["S1_M_front","S1_M_window","S1_M_tongue"]}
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


STAGES = {1: stage1}
