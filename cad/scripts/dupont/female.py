"""Female part (socket). Mated position: the female cavity is at Y < 0.

XY_Plane sketch: local (x, y) = global (X, Y).
XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
from .male import latch_xy, pin_mark, tab_rects_yz, tabs, tongue_features
from .lib import hide_sketches, pad, pocket, poly_sketch, rect

Z_CAV_TOP = "floor_t + H_cav"
Y_REAR = "-(body_len + relief_len)"


def housing_yz():
    """The 14 mm housing in its female cavity (construction)."""
    return rect("-(lip_t + house_l)", "-lip_t", "floor_t", "floor_t + house_h")


def socket_inner_xz():
    """Socket inner profile (XZ), one 6-vertex loop: the roof steps up to z_key_top on
    the blade side (polarization)."""
    return [
        ("x_sock_neg", "-clr_mate"),
        ("x_sock_pos", "-clr_mate"),
        ("x_sock_pos", "z_key_top"),
        ("key_x - clr_mate", "z_key_top"),
        ("key_x - clr_mate", "z_sock_top"),
        ("x_sock_neg", "z_sock_top"),
    ]


def stage1_sketches(body):
    doc = body.Document
    # Plan section (XY) at the male mid-height: rear and relief walls, bulkhead beside
    # the lip aperture, socket walls with the latch window; the mated male latch
    # (construction).
    poly_sketch(body, "S1_F_plan", "XY_Plane", [
        [   # -X side: relief wall, rear wall, bulkhead, socket wall
            ("x_out_neg", Y_REAR),
            ("-W_cav/2", Y_REAR),
            ("-W_cav/2", "0"),
            ("x_sock_neg", "0"),
            ("x_sock_neg", "sock_depth"),
            ("x_out_neg", "sock_depth"),
        ],
        [   # +X side up to the window
            ("W_cav/2", Y_REAR),
            ("W_body/2", Y_REAR),
            ("W_body/2", "-lip_t"),
            ("x_out_pos", "-lip_t"),
            ("x_out_pos", "win_front"),
            ("x_sock_pos", "win_front"),
            ("x_sock_pos", "0"),
            ("W_cav/2", "0"),
        ],
        rect("x_sock_pos", "x_out_pos", "win_rear", "sock_depth"),   # behind the window
    ], construction=[latch_xy()], offset="H_body/2")

    # Front section (XZ) of the socket: outer and the stepped inner loop.
    poly_sketch(body, "S1_F_front", "XZ_Plane", [
        rect("x_out_neg", "x_out_pos", "z_out_bot", "z_out_top"),
        socket_inner_xz(),
    ])

    # Tongue section (YZ, through a tongue): floor, tongue, hook, lip, recess; housing
    # and the tab positions (construction).
    fl = "floor_t"
    poly_sketch(body, "S1_F_tongue", "YZ_Plane", [
        [
            ("0", "z_out_bot"),
            ("0", fl + " + lip_in"),
            ("-lip_t", fl + " + lip_in"),
            ("-lip_t", fl),
            ("-y_t_catch", fl),
            ("-(y_t_catch - tongue_rake_d)", fl + " + tongue_hook_h"),   # raked catch face
            ("-(y_t_catch + tongue_hook_flat)", fl + " + tongue_hook_h"),
            ("-(y_t_catch + tongue_hook_flat + tongue_ramp)", fl),
            ("-y_t_end", fl),
            ("-y_t_end", "0"),
            ("-y_t_root", "0"),          # recess under the tongue starts here
            ("-y_t_root", "z_out_bot"),
        ],
        rect("-lip_t", "0", Z_CAV_TOP + " - lip_in", Z_CAV_TOP),
    ], construction=[housing_yz()] + tab_rects_yz(doc, -1))


def stage2_blocking(body):
    """Solid volumes only: rear block, bulkhead, socket. No cavity, lip aperture,
    recess, socket inner or window. Not symmetric in X: XY sketches at Z z_out_bot,
    padded to +Z."""
    def prism(name, loop, top):
        sk = poly_sketch(body, "B2_F_" + name, "XY_Plane", [loop], offset="z_out_bot")
        pad(body, "B2_F_%s_pad" % name, sk, top + " - z_out_bot")

    prism("rear", rect("x_out_neg", "W_body/2", Y_REAR, "-lip_t"), "H_body")
    prism("bulkhead", rect("x_out_neg", "x_out_pos", "-lip_t", "0"), "z_out_top")
    prism("socket", rect("x_out_neg", "x_out_pos", "0", "sock_depth"), "z_out_top")


def stage3_cavities(body):
    """Cavity, lip aperture and relief gap (YZ sketches, pockets symmetric in X), the
    recess under the tongues (XY) and the stepped socket inner (XZ)."""
    sk = poly_sketch(body, "C3_F_cavity", "YZ_Plane",
                     [rect("-body_len", "-lip_t", "floor_t", Z_CAV_TOP)])
    pocket(body, "C3_F_cavity_pocket", sk, "W_cav", symmetric=True)
    sk = poly_sketch(body, "C3_F_lip", "YZ_Plane",
                     [rect("-lip_t", "0", "floor_t + lip_in", Z_CAV_TOP + " - lip_in")])
    pocket(body, "C3_F_lip_pocket", sk, "W_cav", symmetric=True)
    # Relief gap: everything between the two relief walls, full height.
    sk = poly_sketch(body, "C3_F_relief", "YZ_Plane",
                     [rect(Y_REAR, "-body_len", "z_out_bot", "H_body")])
    pocket(body, "C3_F_relief_pocket", sk, "W_cav", symmetric=True)
    # Recess under the tongues, open to the +X face (no skirt on +X). XY sketch at Z 0,
    # pocket to -Z. It includes the part under the relief walls.
    sk = poly_sketch(body, "C3_F_recess", "XY_Plane",
                     [rect("-W_cav/2", "W_body/2", Y_REAR, "-y_t_root")])
    pocket(body, "C3_F_recess_pocket", sk, "-z_out_bot")
    # Socket inner: XZ sketch at Y = 0. Its normal is -Y; a pocket (not reversed) cuts
    # against it, to +Y.
    sk = poly_sketch(body, "C3_F_socket", "XZ_Plane", [socket_inner_xz()])
    pocket(body, "C3_F_socket_pocket", sk, "sock_depth")


def stage4_latches(body):
    """Latch window through the +X socket wall, then the tongues."""
    # YZ sketch at the outer face; the pocket cuts against the +X normal.
    sk = poly_sketch(body, "L4_F_window", "YZ_Plane", [
        rect("win_front", "win_rear", "hook_inset - win_clr_z",
             "H_body - hook_inset + win_clr_z"),
    ], offset="x_out_pos")
    pocket(body, "L4_F_window_pocket", sk, "sock_wall")
    tongue_features(body, "F", -1)


def tie_notches(body):
    """Female cable-tie notches: depth tie_d, Y from -(tie_y0 + tie_w), tie_w long. The -X
    wall reaches x_out_neg and goes down to z_out_bot; the +X wall stands on Z 0 (no
    skirt). Two YZ sketches at X W_body/2, both cut toward -X."""
    y0, y1 = "-(tie_y0 + tie_w)", "-tie_y0"
    # -X bottom notch and the top notches: through both walls, out of the -X face.
    sk = poly_sketch(body, "D5_F_tie", "YZ_Plane", [
        rect(y0, y1, "z_out_bot", "z_out_bot + tie_d"),
        rect(y0, y1, "H_body - tie_d", "H_body"),
    ], offset="W_body/2")
    pocket(body, "D5_F_tie_pocket", sk, "W_body/2 - x_out_neg")
    # +X bottom notch: it stops in the relief gap, short of the -X wall.
    sk = poly_sketch(body, "D5_F_tie_pos", "YZ_Plane", [rect(y0, y1, "0", "tie_d")],
                     offset="W_body/2")
    pocket(body, "D5_F_tie_pos_pocket", sk, "W_body/2")


def stage5_details(body):
    """Break-off tabs, cable-tie notches and pin-1 mark."""
    tabs(body, "F", -1)
    tie_notches(body)
    pin_mark(body, "F", -1)


def build(doc, stage):
    body = doc.addObject("PartDesign::Body", "Body")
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
