"""Male part (socket). Mated position: the male cavity is at Y < 0.

XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
from .lib import poly_sketch, rect

Z_CAV_TOP = "floor_t + H_cav"


def housing_yz():
    """The 14 mm housing in its male cavity (construction)."""
    return rect("-(lip_t + house_l)", "-lip_t", "floor_t", "floor_t + house_h")


def stage1_sketches(body):
    # Front section (XZ) of the socket: outer, inner (lower + channel as one loop).
    # The shoulder slopes from the lower inner to the channel top (no flat overhang).
    lo = "W_body/2 + clr_mate"
    zl = "H_body + clr_mate"
    poly_sketch(body, "S1_M_front", "XZ_Plane", [
        rect("-W_out/2", "W_out/2", "z_out_bot", "z_out_top"),
        [
            ("-(%s)" % lo, "-clr_mate"),
            (lo, "-clr_mate"),
            (lo, zl),
            ("x_sock_top", "z_sock_top"),
            ("-x_sock_top", "z_sock_top"),
            ("-(%s)" % lo, zl),
        ],
    ])

    # Window section (YZ, X = 0): bulkhead with lip aperture, socket floor, socket roof, window.
    poly_sketch(body, "S1_M_window", "YZ_Plane", [
        [   # bulkhead below the aperture + socket floor
            ("-lip_t", "z_out_bot"),
            ("sock_depth", "z_out_bot"),
            ("sock_depth", "-clr_mate"),
            ("0", "-clr_mate"),
            ("0", "floor_t + lip_in"),
            ("-lip_t", "floor_t + lip_in"),
        ],
        [   # bulkhead above the aperture + socket roof in front of the window
            ("-lip_t", Z_CAV_TOP + " - lip_in"),
            ("0", Z_CAV_TOP + " - lip_in"),
            ("0", "z_sock_top"),
            ("win_front", "z_sock_top"),
            ("win_front", "z_out_top"),
            ("-lip_t", "z_out_top"),
        ],
        rect("win_rear", "sock_depth", "z_sock_top", "z_out_top"),  # roof behind the window
    ], construction=[housing_yz()])

    # Tongue section (YZ, through a tongue): floor, tongue, hook, lip, recess, housing.
    fl = "floor_t"
    poly_sketch(body, "S1_M_tongue", "YZ_Plane", [
        [
            ("0", "z_out_bot"),
            ("0", fl + " + lip_in"),
            ("-lip_t", fl + " + lip_in"),
            ("-lip_t", fl),
            ("-y_t_catch", fl),
            ("-y_t_catch", fl + " + tongue_hook_h"),
            ("-(y_t_catch + tongue_hook_flat)", fl + " + tongue_hook_h"),
            ("-(y_t_catch + tongue_hook_flat + tongue_ramp)", fl),
            ("-y_t_end", fl),
            ("-y_t_end", "0"),
            ("-y_t_root", "0"),          # recess under the tongue starts here
            ("-y_t_root", "z_out_bot"),
        ],
        rect("-lip_t", "0", Z_CAV_TOP + " - lip_in", Z_CAV_TOP),
    ], construction=[housing_yz()])


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", "Body")
    stage1_sketches(body)
    return body
