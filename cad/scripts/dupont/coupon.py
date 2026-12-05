"""Coupons (Task 5).

Tolerance coupon: three female bodies (no arm, no fins) in one document, N = 5 (the widest
roof bridge), clr_x = 0.15 / 0.25 / 0.35, clr_z unchanged. Each body has its own Params
sheet (Params_015, ...) and object-name prefix (C015_, ...). 1 / 2 / 3 ID notches on the
+X wall top tell them apart.

Latch coupon: a 4-way mating pair. Female at stage 5 (it needs the arm rib to print);
male at stage 5 with all material at Y < -latch_cut removed (tongues and tongue rib).
"""
from . import female, male
from .lib import context, hide_sketches, new_doc, params_sheet, pocket, poly_sketch, rect, sheet_expr
from .params import COUPON_PARAMS

# Tolerance coupon: clr_x value -> number of ID notches.
NOTCHES = {0.15: 1, 0.25: 2, 0.35: 3}
CLEARANCES = sorted(NOTCHES)
N_COUPON = 5        # the widest roof bridge
N_LATCH = 4         # with N = 2 the fins are wider than the body


def tag(clr):
    return "%03d" % int(round(clr*100))


def sheet_name(clr):
    return "Params_" + tag(clr)


def prefix(clr):
    return "C%s_" % tag(clr)


def id_notches(body, k):
    """k notches cut down from the top into the +X wall: X W_body/2 - cpn_notch_d..W_body/2,
    Z H_body - cpn_notch_d..H_body, Y cpn_notch_y0 + j*cpn_notch_step, length cpn_notch_w.
    XY sketch moved up to H_body, pocket down."""
    loops = []
    for j in range(k):
        y0 = "cpn_notch_y0 + %d*cpn_notch_step" % j
        loops.append(rect("W_body/2 - cpn_notch_d", "W_body/2", y0, "%s + cpn_notch_w" % y0))
    sk = poly_sketch(body, "K5_id", "XY_Plane", loops, offset="H_body")
    pocket(body, "K5_id_pocket", sk, "cpn_notch_d")


def build(doc, clr):
    """One tolerance coupon body in doc: female stage 5 without the arm, N = 5, clr_x = clr.
    Bodies are placed in X by their index: (i - 1)*(W_body + cpn_gap)."""
    assert clr in NOTCHES, clr
    i = CLEARANCES.index(clr)
    with context(sheet_name(clr), prefix(clr)):
        params_sheet(doc, {"N": N_COUPON, "clr_x": clr}, extra=COUPON_PARAMS)
        body = female.build(doc, 5, arm=False)
        id_notches(body, NOTCHES[clr])
        body.Label = "coupon_clr_%s" % tag(clr)
        body.setExpression(".Placement.Base.x", sheet_expr("(%d)*(W_body + cpn_gap)" % (i - 1)))
        doc.recompute()
        hide_sketches(doc)
    return body


def latch_cut(body):
    """Remove all male material at Y < -latch_cut (YZ sketch to the rear face, pocket
    through W_out)."""
    sk = poly_sketch(body, "K5_M_latch_cut", "YZ_Plane",
                     [rect("-(body_len + relief_len)", "-latch_cut", "z_out_bot", "z_out_top")])
    pocket(body, "K5_M_latch_cut_pocket", sk, "W_out", symmetric=True)


def build_latch():
    """Latch coupon pair: documents coupon_latch_female and coupon_latch_male."""
    out = []
    for part, builder in (("female", female), ("male", male)):
        doc = new_doc("coupon_latch_%s" % part)
        params_sheet(doc, {"N": N_LATCH}, extra=COUPON_PARAMS)
        body = builder.build(doc, 5)
        if part == "male":
            latch_cut(body)
        hide_sketches(doc)
        doc.recompute()
        out.append(doc)
    return tuple(out)
