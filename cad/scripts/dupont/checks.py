"""Stage checks. f = female document, m = male document."""
from .lib import val, width_x, zmax, ymin, ymax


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


STAGES = {1: stage1}
