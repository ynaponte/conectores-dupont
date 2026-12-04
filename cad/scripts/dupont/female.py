"""Female part (plug).

XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
import math

import FreeCAD as App
import Part
import Sketcher

from .lib import evaluate, hide_sketches, pad, plane, pocket, poly_sketch, rect, sheet_expr, val

# Frequent alias expressions
Z_CAV_TOP = "floor_t + H_cav"


def housing_yz():
    """The 14 mm housing in its female cavity (construction)."""
    return rect("lip_t", "lip_t + house_l", "floor_t", "floor_t + house_h")


def root_arm_yz():
    """Root block + arm side outline (no hook, no pad), Y 0..y_arm_end."""
    return [
        ("0", "H_body"),
        ("root_len", "H_body"),
        ("root_len", "z_arm_bot"),
        ("y_arm_end", "z_arm_bot"),
        ("y_arm_end", "z_arm_top"),
        ("0", "z_arm_top"),
    ]


def fin_yz():
    """Stepped fin side profile: full height (to z_arm_top) inside the socket,
    lowered to z_arm_bot from fin_step_y, so that the thumb can press the pad."""
    return [
        ("0", "H_body"),
        ("body_len", "H_body"),
        ("body_len", "z_arm_bot"),
        ("fin_step_y", "z_arm_bot"),
        ("fin_step_y", "z_arm_top"),
        ("0", "z_arm_top"),
    ]


def stage1_sketches(body):
    # Front section (XZ): body, cavity, lip aperture, arm, fins.
    poly_sketch(body, "S1_F_front", "XZ_Plane", [
        rect("-W_body/2", "W_body/2", "0", "H_body"),
        rect("-W_cav/2", "W_cav/2", "floor_t", Z_CAV_TOP),
        rect("-W_cav/2", "W_cav/2", "floor_t + lip_in", Z_CAV_TOP + " - lip_in"),
        rect("-arm_w/2", "arm_w/2", "z_arm_bot", "z_arm_top"),
        rect("-fin_half", "-(fin_half - fin_t)", "H_body", "z_arm_top"),
        rect("fin_half - fin_t", "fin_half", "H_body", "z_arm_top"),
    ])

    # Arm section (YZ, X = 0): body roof + root block + arm + pad + hook, one outline.
    zt = "z_arm_top"
    poly_sketch(body, "S1_F_arm", "YZ_Plane", [[
        ("0", Z_CAV_TOP),
        ("body_len", Z_CAV_TOP),
        ("body_len", "H_body"),
        ("root_len", "H_body"),
        ("root_len", "z_arm_bot"),
        ("y_arm_end", "z_arm_bot"),
        ("y_arm_end", zt),
        ("pad_start + pad_step + pad_len", zt),
        ("pad_start + pad_step + pad_len", zt + " + pad_h"),
        ("pad_start + pad_step", zt + " + pad_h"),
        ("pad_start + pad_step", zt),
        ("pad_start + pad_len", zt),
        ("pad_start + pad_len", zt + " + pad_h"),
        ("pad_start", zt + " + pad_h"),
        ("pad_start", zt),
        ("y_arm_catch", zt),
        ("y_arm_catch", zt + " + hook_h"),
        ("y_arm_catch - hook_flat", zt + " + hook_h"),
        ("y_arm_catch - hook_flat - hook_ramp", zt),
        ("0", zt),
    ]], construction=[housing_yz()])

    # Tongue section (YZ, through a tongue): floor, tongue, hook, lip, housing.
    fl = "floor_t"
    poly_sketch(body, "S1_F_tongue", "YZ_Plane", [
        [
            ("0", "0"),
            ("y_t_end", "0"),
            ("y_t_end", fl),
            ("y_t_catch + tongue_hook_flat + tongue_ramp", fl),
            ("y_t_catch + tongue_hook_flat", fl + " + tongue_hook_h"),
            ("y_t_catch", fl + " + tongue_hook_h"),
            ("y_t_catch", fl),
            ("lip_t", fl),
            ("lip_t", fl + " + lip_in"),
            ("0", fl + " + lip_in"),
        ],
        rect("0", "lip_t", Z_CAV_TOP + " - lip_in", Z_CAV_TOP),
    ], construction=[housing_yz()])

    # Fin section (YZ, through a fin): stepped fin; body roof and arm (construction).
    poly_sketch(body, "S1_F_fin", "YZ_Plane", [fin_yz()], construction=[
        rect("0", "body_len", Z_CAV_TOP, "H_body"),
        root_arm_yz(),
    ])


def stage2_blocking(body):
    """Outer volumes only. No cavity, hook, pad, slit or tie notch."""
    # Body and relief length (solid prisms at stage 2), full width W_body.
    sk = poly_sketch(body, "B2_F_body", "YZ_Plane", [rect("0", "body_len", "0", "H_body")])
    pad(body, "B2_F_body_pad", sk, "W_body", symmetric=True)
    sk = poly_sketch(body, "B2_F_relief", "YZ_Plane",
                     [rect("body_len", "body_len + relief_len", "0", "H_body")])
    pad(body, "B2_F_relief_pad", sk, "W_body", symmetric=True)

    # Root block + arm, width arm_w.
    sk = poly_sketch(body, "B2_F_arm", "YZ_Plane", [root_arm_yz()])
    pad(body, "B2_F_arm_pad", sk, "arm_w", symmetric=True)

    # Fins (XZ sketches, padded to +Y). Low part to body_len, high part to fin_step_y:
    # this is the step of S1_F_fin.
    xin, xout = "fin_half - fin_t", "fin_half"
    sk = poly_sketch(body, "B2_F_fin_low", "XZ_Plane", [
        rect("-(%s)" % xout, "-(%s)" % xin, "H_body", "z_arm_bot"),
        rect(xin, xout, "H_body", "z_arm_bot"),
    ])
    pad(body, "B2_F_fin_low_pad", sk, "body_len", reverse=True)
    sk = poly_sketch(body, "B2_F_fin_high", "XZ_Plane", [
        rect("-(%s)" % xout, "-(%s)" % xin, "z_arm_bot", "z_arm_top"),
        rect(xin, xout, "z_arm_bot", "z_arm_top"),
    ])
    pad(body, "B2_F_fin_high_pad", sk, "fin_step_y", reverse=True)


def stage3_cavities(body):
    """Cavity, lip aperture and relief gap. YZ sketches, pockets symmetric in X."""
    sk = poly_sketch(body, "C3_F_cavity", "YZ_Plane",
                     [rect("lip_t", "body_len", "floor_t", Z_CAV_TOP)])
    pocket(body, "C3_F_cavity_pocket", sk, "W_cav", symmetric=True)
    sk = poly_sketch(body, "C3_F_lip", "YZ_Plane",
                     [rect("0", "lip_t", "floor_t + lip_in", Z_CAV_TOP + " - lip_in")])
    pocket(body, "C3_F_lip_pocket", sk, "W_cav", symmetric=True)
    # Relief gap: everything between the two relief walls, full height.
    sk = poly_sketch(body, "C3_F_relief", "YZ_Plane",
                     [rect("body_len", "body_len + relief_len", "0", "H_body")])
    pocket(body, "C3_F_relief_pocket", sk, "W_cav", symmetric=True)


def root_fillet_sketch(body, name):
    """Concave fillet, radius root_fillet, in the lower arm root corner
    (Y root_len, Z z_arm_bot). Corner -> A (on the arm underside) -> arc -> B
    (on the root block face) -> corner. Arc center (root_len + r, z_arm_bot - r)."""
    doc = body.Document
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(plane(body, "YZ_Plane"), "")]
    sk.MapMode = "FlatFace"
    y, z, r = (evaluate(doc, e) for e in ("root_len", "z_arm_bot", "root_fillet"))
    V = App.Vector
    g0 = sk.addGeometry(Part.LineSegment(V(y, z, 0), V(y + r, z, 0)))
    circ = Part.Circle(V(y + r, z - r, 0), V(0, 0, 1), r)
    g1 = sk.addGeometry(Part.ArcOfCircle(circ, math.pi / 2, math.pi))   # A (pi/2) -> B (pi)
    g2 = sk.addGeometry(Part.LineSegment(V(y, z - r, 0), V(y, z, 0)))
    C = Sketcher.Constraint
    for a, pa, b, pb in ((g0, 2, g1, 1), (g1, 2, g2, 1), (g2, 2, g0, 1)):
        sk.addConstraint(C("Coincident", a, pa, b, pb))
    dims = [
        (C("DistanceX", -1, 1, g0, 1, y), "root_len"),                    # corner
        (C("DistanceY", -1, 1, g0, 1, z), "z_arm_bot"),
        (C("DistanceX", -1, 1, g1, 3, y + r), "root_len + root_fillet"),  # arc center
        (C("DistanceY", -1, 1, g1, 3, z - r), "z_arm_bot - root_fillet"),
        (C("Radius", g1, r), "root_fillet"),
        (C("DistanceX", -1, 1, g1, 1, y + r), "root_len + root_fillet"),  # A above the center
        (C("DistanceY", -1, 1, g1, 2, z - r), "z_arm_bot - root_fillet"), # B level with it
    ]
    for c, e in dims:
        i = sk.addConstraint(c)
        sk.setExpression("Constraints[%d]" % i, sheet_expr(e))
    doc.recompute()
    return sk


def stage4_latches(body):
    """Arm hook, pad ridges, arm root fillet; tongue slits, floor removal,
    tongue hooks and nail steps."""
    zt = "z_arm_top"
    # Arm hook (YZ), width arm_w. The ramp leads (low Y), the catch face is at y_arm_catch.
    sk = poly_sketch(body, "L4_F_hook", "YZ_Plane", [[
        ("y_arm_catch - hook_flat - hook_ramp", zt),
        ("y_arm_catch - hook_flat", zt + " + hook_h"),
        ("y_arm_catch", zt + " + hook_h"),
        ("y_arm_catch", zt),
    ]])
    pad(body, "L4_F_hook_pad", sk, "arm_w", symmetric=True)
    # Thumb pad: two ridges.
    sk = poly_sketch(body, "L4_F_ridges", "YZ_Plane", [
        rect("pad_start", "pad_start + pad_len", zt, zt + " + pad_h"),
        rect("pad_start + pad_step", "pad_start + pad_step + pad_len", zt, zt + " + pad_h"),
    ])
    pad(body, "L4_F_ridges_pad", sk, "arm_w", symmetric=True)
    # Arm root fillet (lower corner).
    sk = root_fillet_sketch(body, "L4_F_root_fillet")
    pad(body, "L4_F_root_fillet_pad", sk, "arm_w", symmetric=True)

    tongue_features(body, "F", +1)


def tongue_features(body, tag, sg):
    """Slits, floor removal, tongue hooks and nail steps. sg = +1 female, -1 male (Y -> -Y).
    Shared by female and male: the male values are the female values mirrored in Y."""
    def y(e):
        return e if sg > 0 else "-(%s)" % e

    def ys(y0, y1):
        """Two female Y values -> (low, high) Y on this part."""
        return (y(y0), y(y1)) if sg > 0 else (y(y1), y(y0))

    def yrect(y0, y1, z0, z1):          # YZ sketch
        return rect(*ys(y0, y1), z0, z1)

    def xyrect(x0, x1, y0, y1):         # XY sketch
        return rect(x0, x1, *ys(y0, y1))

    doc = body.Document
    n = int(round(val(doc, "N")))
    fl = "floor_t"
    # Tongue slits: N+1, width pitch - tongue_w, Z 0..floor_t (XY sketch, pocket to +Z).
    hs = "(pitch - tongue_w)/2"
    slits = []
    for k in range(n + 1):
        xc = "(%d - N/2)*pitch" % k
        slits.append(xyrect("%s - %s" % (xc, hs), "%s + %s" % (xc, hs), "y_t_root", "y_t_end"))
    sk = poly_sketch(body, "L4_%s_slits" % tag, "XY_Plane", slits)
    pocket(body, "L4_%s_slits_pocket" % tag, sk, fl, reverse=True)
    # Floor removal behind the tongue ends, full cavity width.
    sk = poly_sketch(body, "L4_%s_floor" % tag, "YZ_Plane", [yrect("y_t_end", "body_len", "0", fl)])
    pocket(body, "L4_%s_floor_pocket" % tag, sk, "W_cav", symmetric=True)
    # Tongue hooks: footprint (XY) padded up to the hook top, then the ramp is cut (YZ).
    hw = "tongue_w/2"
    feet = []
    for i in range(n):
        xc = "(%d - (N - 1)/2)*pitch" % i
        feet.append(xyrect("%s - %s" % (xc, hw), "%s + %s" % (xc, hw),
                           "y_t_catch", "y_t_catch + tongue_hook_flat + tongue_ramp"))
    sk = poly_sketch(body, "L4_%s_thook" % tag, "XY_Plane", feet)
    pad(body, "L4_%s_thook_pad" % tag, sk, fl + " + tongue_hook_h")
    top = fl + " + tongue_hook_h"
    sk = poly_sketch(body, "L4_%s_tramp" % tag, "YZ_Plane", [[
        (y("y_t_catch + tongue_hook_flat"), top),
        (y("y_t_catch + tongue_hook_flat + tongue_ramp"), top),
        (y("y_t_catch + tongue_hook_flat + tongue_ramp"), fl),
    ]])
    pocket(body, "L4_%s_tramp_pocket" % tag, sk, "W_cav", symmetric=True)
    # Nail steps under the tongue ends (slits between the tongues: one cut, cavity width).
    sk = poly_sketch(body, "L4_%s_nail" % tag, "YZ_Plane",
                     [yrect("y_t_end - nail_l", "y_t_end", "0", "nail_h")])
    pocket(body, "L4_%s_nail_pocket" % tag, sk, "W_cav", symmetric=True)


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", "Body")
    stage1_sketches(body)
    if stage >= 2:
        stage2_blocking(body)
    if stage >= 3:
        stage3_cavities(body)
    if stage >= 4:
        stage4_latches(body)
    if stage >= 2:
        hide_sketches(doc)
    return body
