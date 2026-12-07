"""Female part (plug).

XY_Plane sketch: local (x, y) = global (X, Y).
XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
import math

import FreeCAD as App
import Part
import Sketcher

from .lib import (evaluate, hide_sketches, oname, pad, plane, pocket, poly_sketch, rect,
                  sheet_expr, val)

# Frequent alias expressions
Z_CAV_TOP = "floor_t + H_cav"
Y_REAR = "body_len + relief_len_f"


def housing_yz():
    """The 14 mm housing in its female cavity (construction)."""
    return rect("lip_t", "lip_t + house_l", "floor_t", "floor_t + house_h")


def housings_xy(doc):
    """The N 14 mm housings seen from above (construction)."""
    n = int(round(val(doc, "N")))
    out = []
    for i in range(n):
        xc = "(%d - (N - 1)/2)*pitch" % i
        out.append(rect("%s - house_w/2" % xc, "%s + house_w/2" % xc, "lip_t", "lip_t + house_l"))
    return out


def tab_ys(doc, sg):
    """(low, high) Y expressions of the break-off tabs of a tongue slit: tab_n equally
    spaced from the tongue root to the tongue end, then one that ends tab_gap short of the tip.
    sg = +1 female, -1 male (Y -> -Y)."""
    n = int(round(val(doc, "tab_n")))
    centres = ["y_t_root + %d*(y_t_end - y_t_root)/(tab_n + 1)" % j for j in range(1, n + 1)]
    centres.append("y_t_end - tab_gap - tab_t/2")
    out = []
    for yc in centres:
        y0, y1 = "%s - tab_t/2" % yc, "%s + tab_t/2" % yc
        out.append((y0, y1) if sg > 0 else ("-(%s)" % y1, "-(%s)" % y0))
    return out


def tab_rects_yz(doc, sg):
    """The break-off tab positions in a tongue slit (construction).
    sg = +1 female, -1 male (Y -> -Y)."""
    return [rect(y0, y1, "0", "tab_h") for y0, y1 in tab_ys(doc, sg)]


def latch_xy():
    """Plan outline of the side latch: root block, blade, hook, thumb pad and its two
    ridges, one loop. The blade root corner is sharp here (the fillet comes later)."""
    face = "x_blade_out + pad_out"
    top = face + " + ridge_h"
    ridges = []
    for y0 in ("ridge_y", "ridge_y + ridge_step"):
        y1 = y0 + " + ridge_w"
        ridges += [(face, y0), (top, y0), (top, y1), (face, y1)]
    return [
        ("W_body/2", "0"),
        ("x_blade_out", "0"),
        ("x_blade_out", "y_catch - hook_flat - hook_ramp"),
        ("x_blade_out + hook_h", "y_catch - hook_flat"),
        ("x_blade_out + hook_h", "y_catch"),
        ("x_blade_out", "y_catch"),
        ("x_blade_out", "pad_y0"),
        (face, "pad_y0 + pad_ramp"),
    ] + ridges + [
        (face, "blade_end - pad_chf"),
        (face + " - pad_chf", "blade_end"),
        ("x_blade_in", "blade_end"),
        ("x_blade_in", "root_len"),
        ("W_body/2", "root_len"),
    ]


def stage1_sketches(body):
    doc = body.Document
    # Plan section (XY) at mid-height: side walls (they go on as the relief walls), the
    # +X wall step, the side latch and the guard; the housings (construction).
    poly_sketch(body, "S1_F_plan", "XY_Plane", [
        rect("-W_body/2", "-W_cav/2", "0", Y_REAR),
        [
            ("W_cav/2", "0"),
            ("W_body/2", "0"),
            ("W_body/2", "wall_step_y"),
            ("W_body/2 - wall_step", "wall_step_y"),
            ("W_body/2 - wall_step", Y_REAR),
            ("W_cav/2", Y_REAR),
        ],
        latch_xy(),
        rect("W_body/2 - wall_step", "x_blade_out", "guard_y0", "guard_y0 + guard_t"),
    ], construction=housings_xy(doc), offset="H_body/2")

    # Front section (XZ): body, cavity, lip aperture, blade, key step.
    poly_sketch(body, "S1_F_front", "XZ_Plane", [
        rect("-W_body/2", "W_body/2", "0", "H_body"),
        rect("-W_cav/2", "W_cav/2", "floor_t", Z_CAV_TOP),
        rect("-W_cav/2", "W_cav/2", "floor_t + lip_in", Z_CAV_TOP + " - lip_in"),
        rect("x_blade_in", "x_blade_out", "0", "H_body"),
        rect("key_x", "W_body/2", "H_body", "H_body + key_h"),
    ])

    # Tongue section (YZ, through a tongue): floor, tongue, hook, lip; housing and the
    # tab positions (construction).
    fl = "floor_t"
    poly_sketch(body, "S1_F_tongue", "YZ_Plane", [
        [
            ("0", "0"),
            ("y_t_end", "0"),
            ("y_t_end", fl),
            ("y_t_catch + tongue_hook_flat + tongue_ramp", fl),
            ("y_t_catch + tongue_hook_flat", fl + " + tongue_hook_h"),
            ("y_t_catch - tongue_rake_d", fl + " + tongue_hook_h"),   # raked catch face
            ("y_t_catch", fl),
            ("lip_t", fl),
            ("lip_t", fl + " + lip_in"),
            ("0", fl + " + lip_in"),
        ],
        rect("0", "lip_t", Z_CAV_TOP + " - lip_in", Z_CAV_TOP),
    ], construction=[housing_yz()] + tab_rects_yz(doc, +1))


def stage2_blocking(body):
    """Solid volumes only: body, relief, root block, blade, thumb-pad outline, guard,
    key step. No cavity, lip, slit, wall step, hook or ridge.
    XY sketches, padded to +Z. Each pad must touch the solid before it."""
    def prism(name, loop, length="H_body", offset=None):
        sk = poly_sketch(body, "B2_F_" + name, "XY_Plane", [loop], offset=offset)
        pad(body, "B2_F_%s_pad" % name, sk, length)

    prism("body", rect("-W_body/2", "W_body/2", "0", "body_len"))
    prism("relief", rect("-W_body/2", "W_body/2", "body_len", Y_REAR))
    # Side latch: a prong, joined to the body only by the root block.
    prism("root", rect("W_body/2", "x_blade_in", "0", "root_len"))
    prism("blade", rect("x_blade_in", "x_blade_out", "0", "blade_end"))
    face = "x_blade_out + pad_out"
    prism("thumb", [
        ("x_blade_out", "pad_y0"),
        (face, "pad_y0 + pad_ramp"),
        (face, "blade_end - pad_chf"),
        (face + " - pad_chf", "blade_end"),
        ("x_blade_out", "blade_end"),
    ])
    prism("guard", rect("W_body/2 - wall_step", "x_blade_out", "guard_y0", "guard_y0 + guard_t"))
    prism("key", rect("key_x", "W_body/2", "0", "sock_depth"), "key_h", offset="H_body")


def stage3_cavities(body):
    """Cavity, lip aperture and relief gap (YZ sketches, pockets symmetric in X) and the
    +X wall step (XY sketch, pocket to +Z)."""
    sk = poly_sketch(body, "C3_F_cavity", "YZ_Plane",
                     [rect("lip_t", "body_len", "floor_t", Z_CAV_TOP)])
    pocket(body, "C3_F_cavity_pocket", sk, "W_cav", symmetric=True)
    sk = poly_sketch(body, "C3_F_lip", "YZ_Plane",
                     [rect("0", "lip_t", "floor_t + lip_in", Z_CAV_TOP + " - lip_in")])
    pocket(body, "C3_F_lip_pocket", sk, "W_cav", symmetric=True)
    # Relief gap: everything between the two relief walls, full height.
    sk = poly_sketch(body, "C3_F_relief", "YZ_Plane",
                     [rect("body_len", Y_REAR, "0", "H_body")])
    pocket(body, "C3_F_relief_pocket", sk, "W_cav", symmetric=True)
    # +X wall step. The guard's Y range stays: the guard is joined to the wall there.
    x0 = "W_body/2 - wall_step"
    sk = poly_sketch(body, "C3_F_step", "XY_Plane", [
        rect(x0, "W_body/2", "wall_step_y", "guard_y0"),
        rect(x0, "W_body/2", "guard_y0 + guard_t", Y_REAR),
    ])
    pocket(body, "C3_F_step_pocket", sk, "H_body", reverse=True)


def root_fillet_sketch(body, name):
    """Concave fillet, radius root_fillet, in the slot corner (x_blade_in, root_len) of
    the blade root (XY). Corner -> B (on the root block face) -> arc -> A (on the blade
    inner face) -> corner. Arc center (x_blade_in - r, root_len + r)."""
    doc = body.Document
    sk = body.newObject("Sketcher::SketchObject", oname(name))
    sk.AttachmentSupport = [(plane(body, "XY_Plane"), "")]
    sk.MapMode = "FlatFace"
    x, y, r = (evaluate(doc, e) for e in ("x_blade_in", "root_len", "root_fillet"))
    V = App.Vector
    g0 = sk.addGeometry(Part.LineSegment(V(x, y, 0), V(x - r, y, 0)))
    circ = Part.Circle(V(x - r, y + r, 0), V(0, 0, 1), r)
    g1 = sk.addGeometry(Part.ArcOfCircle(circ, -math.pi / 2, 0.0))      # B -> A
    g2 = sk.addGeometry(Part.LineSegment(V(x, y + r, 0), V(x, y, 0)))
    C = Sketcher.Constraint
    for a, pa, b, pb in ((g0, 2, g1, 1), (g1, 2, g2, 1), (g2, 2, g0, 1)):
        sk.addConstraint(C("Coincident", a, pa, b, pb))
    dims = [
        (C("DistanceX", -1, 1, g0, 1, x), "x_blade_in"),                    # corner
        (C("DistanceY", -1, 1, g0, 1, y), "root_len"),
        (C("DistanceX", -1, 1, g1, 3, x - r), "x_blade_in - root_fillet"),  # arc center
        (C("DistanceY", -1, 1, g1, 3, y + r), "root_len + root_fillet"),
        (C("Radius", g1, r), "root_fillet"),
        (C("DistanceX", -1, 1, g1, 1, x - r), "x_blade_in - root_fillet"),  # B under the center
        (C("DistanceY", -1, 1, g1, 2, y + r), "root_len + root_fillet"),    # A level with it
    ]
    for c, e in dims:
        i = sk.addConstraint(c)
        sk.setExpression("Constraints[%d]" % i, sheet_expr(e))
    doc.recompute()
    return sk


def stage4_latches(body):
    """Blade root fillet, hook and thumb-pad ridges; then the tongues."""
    pad(body, "L4_F_fillet_pad", root_fillet_sketch(body, "L4_F_fillet"), "H_body")
    # Hook on the blade +X face, inset in Z. The ramp leads (low Y), the catch face is at
    # y_catch.
    sk = poly_sketch(body, "L4_F_hook", "XY_Plane", [[
        ("x_blade_out", "y_catch - hook_flat - hook_ramp"),
        ("x_blade_out + hook_h", "y_catch - hook_flat"),
        ("x_blade_out + hook_h", "y_catch"),
        ("x_blade_out", "y_catch"),
    ]], offset="hook_inset")
    pad(body, "L4_F_hook_pad", sk, "H_body - 2*hook_inset")
    face = "x_blade_out + pad_out"
    sk = poly_sketch(body, "L4_F_ridges", "XY_Plane", [
        rect(face, face + " + ridge_h", y0, y0 + " + ridge_w")
        for y0 in ("ridge_y", "ridge_y + ridge_step")
    ])
    pad(body, "L4_F_ridges_pad", sk, "H_body")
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
    # Tongue hooks: footprint (XY) padded up to the hook top, then the raked catch face
    # and the ramp are cut (YZ). The catch face top leans tongue_rake_d toward the housing.
    hw = "tongue_w/2"
    feet = []
    for i in range(n):
        xc = "(%d - (N - 1)/2)*pitch" % i
        feet.append(xyrect("%s - %s" % (xc, hw), "%s + %s" % (xc, hw),
                           "y_t_catch - tongue_rake_d", "y_t_catch + tongue_hook_flat + tongue_ramp"))
    sk = poly_sketch(body, "L4_%s_thook" % tag, "XY_Plane", feet)
    pad(body, "L4_%s_thook_pad" % tag, sk, fl + " + tongue_hook_h")
    top = fl + " + tongue_hook_h"
    sk = poly_sketch(body, "L4_%s_trake" % tag, "YZ_Plane", [[
        (y("y_t_catch - tongue_rake_d"), fl),
        (y("y_t_catch"), fl),
        (y("y_t_catch - tongue_rake_d"), top),
    ]])
    pocket(body, "L4_%s_trake_pocket" % tag, sk, "W_cav", symmetric=True)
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


def tabs(body, tag, sg):
    """Break-off tabs: tab_n + 1 in each of the N+1 tongue slits, as loose plates in their own
    body "Tabs", so that they break out easily. X: tab_gap short of both slit faces (the
    parts print on the -X face, so X is up). Y: tab_t. Z: 0..tab_h. The side walls reach
    over the two outer slits, so those tabs stop tab_gap inside on each Z face. Two XY
    sketches (inner slits, outer slits), padded to +Z. sg = +1 female, -1 male (Y -> -Y)."""
    doc = body.Document
    plates = doc.addObject("PartDesign::Body", oname("Tabs"))
    plates.AllowCompound = True
    hs = "((pitch - tongue_w)/2 - tab_gap)"
    n_ways = int(round(val(doc, "N")))
    inner, outer = [], []
    for k in range(n_ways + 1):
        xc = "(%d - N/2)*pitch" % k
        for y0, y1 in tab_ys(doc, sg):
            loop = rect("%s - %s" % (xc, hs), "%s + %s" % (xc, hs), y0, y1)
            (outer if k in (0, n_ways) else inner).append(loop)
    sk = poly_sketch(plates, "D5_%s_tabs" % tag, "XY_Plane", inner)
    pad(plates, "D5_%s_tabs_pad" % tag, sk, "tab_h", solids=len(inner))
    sk = poly_sketch(plates, "D5_%s_tabs_edge" % tag, "XY_Plane", outer, offset="tab_gap")
    pad(plates, "D5_%s_tabs_edge_pad" % tag, sk, "tab_h - 2*tab_gap",
        solids=len(inner) + len(outer))


def tie_notches(body):
    """Female cable-tie notches, top and bottom of both relief walls: depth tie_d, Y from
    tie_y0_f, tie_w long. One YZ sketch, pocket through W_body (the relief gap between the
    walls is already empty). The male has its own (not symmetric in X)."""
    y0, y1 = "tie_y0_f", "tie_y0_f + tie_w"
    sk = poly_sketch(body, "D5_F_tie", "YZ_Plane", [
        rect(y0, y1, "0", "tie_d"),
        rect(y0, y1, "H_body - tie_d", "H_body"),
    ])
    pocket(body, "D5_F_tie_pocket", sk, "W_body", symmetric=True)


def pin_mark(body, tag, sg):
    """Pin-1 mark: equilateral triangle (side mark_size, length mark_len along Y), padded
    mark_h up from the top. Female: on the body top (Z H_body), X center mark_xf, apex at
    Y mark_yf, base at mark_yf + mark_len (it points to -Y, to the male). Male: on the
    socket roof (Z z_out_top), X center mark_xm, base at Y mark_ym, apex at mark_ym +
    mark_len (it points to +Y, to the socket mouth)."""
    if sg > 0:
        x, y, z = "mark_xf", "mark_yf", "H_body"
        tri = [(x, y), ("%s + mark_size/2" % x, "%s + mark_len" % y), ("%s - mark_size/2" % x, "%s + mark_len" % y)]
    else:
        x, y, z = "mark_xm", "mark_ym", "z_out_top"
        tri = [("%s - mark_size/2" % x, y), ("%s + mark_size/2" % x, y), (x, "%s + mark_len" % y)]
    sk = poly_sketch(body, "D5_%s_mark" % tag, "XY_Plane", [tri], offset=z)
    pad(body, "D5_%s_mark_pad" % tag, sk, "mark_h")


def stage5_details(body):
    """Break-off tabs, cable-tie notches and pin-1 mark."""
    tabs(body, "F", +1)
    tie_notches(body)
    pin_mark(body, "F", +1)


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", oname("Body"))
    stage1_sketches(body)
    if stage >= 2:
        stage2_blocking(body)
    if stage >= 3:
        stage3_cavities(body)
    if stage >= 4:
        stage4_latches(body)
    if stage >= 5:
        stage5_details(body)
    if stage >= 2:
        hide_sketches(doc)
    return body
