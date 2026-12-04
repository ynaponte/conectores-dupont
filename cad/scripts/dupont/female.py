"""Female part (plug).

XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
from .lib import poly_sketch, rect

# Frequent alias expressions
Z_CAV_TOP = "floor_t + H_cav"


def housing_yz():
    """The 14 mm housing in its female cavity (construction)."""
    return rect("lip_t", "lip_t + house_l", "floor_t", "floor_t + house_h")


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


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", "Body")
    stage1_sketches(body)
    return body
