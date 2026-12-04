"""Female part (plug).

XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
from .lib import hide_sketches, pad, pocket, poly_sketch, rect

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


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", "Body")
    stage1_sketches(body)
    if stage >= 2:
        stage2_blocking(body)
    if stage >= 3:
        stage3_cavities(body)
    if stage >= 2:
        hide_sketches(doc)
    return body
