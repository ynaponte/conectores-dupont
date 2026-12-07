"""Stage checks. f = female document, m = male document."""
from .lib import val, width_x, ymax, zmax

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


STAGES = {1: stage1}
