"""Male part (socket). Mated position: the male cavity is at Y < 0.

XZ_Plane sketch: local (x, y) = global (X, Z).
YZ_Plane sketch: local (x, y) = global (Y, Z).
"""
from .female import bed_chamfer, pin_mark, tie_notches, tongue_features
from .lib import hide_sketches, pad, pocket, poly_sketch, rect

Z_CAV_TOP = "floor_t + H_cav"


def housing_yz():
    """The 14 mm housing in its male cavity (construction)."""
    return rect("-(lip_t + house_l)", "-lip_t", "floor_t", "floor_t + house_h")


def socket_inner_xz():
    """Socket inner profile (XZ), one 6-vertex loop: lower part + sloped shoulder
    (45 deg or steeper, no flat overhang) up to the channel top."""
    lo = "W_body/2 + clr_mate"
    zl = "H_body + clr_mate"
    return [
        ("-(%s)" % lo, "-clr_mate"),
        (lo, "-clr_mate"),
        (lo, zl),
        ("x_sock_top", "z_sock_top"),
        ("-x_sock_top", "z_sock_top"),
        ("-(%s)" % lo, zl),
    ]


def stage1_sketches(body):
    # Front section (XZ) of the socket: outer, inner (lower + channel as one loop).
    poly_sketch(body, "S1_M_front", "XZ_Plane", [
        rect("-W_out/2", "W_out/2", "z_out_bot", "z_out_top"),
        socket_inner_xz(),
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
            ("-(y_t_catch - tongue_rake_d)", fl + " + tongue_hook_h"),   # raked catch face
            ("-(y_t_catch + tongue_hook_flat)", fl + " + tongue_hook_h"),
            ("-(y_t_catch + tongue_hook_flat + tongue_ramp)", fl),
            ("-y_t_end", fl),
            ("-y_t_end", "0"),
            ("-y_t_root", "0"),          # recess under the tongue starts here
            ("-y_t_root", "z_out_bot"),
        ],
        rect("-lip_t", "0", Z_CAV_TOP + " - lip_in", Z_CAV_TOP),
    ], construction=[housing_yz()])


def stage2_blocking(body):
    """Solid prisms only: rear body, relief length, bulkhead, socket.
    No cavity, lip aperture, socket inner, window, slit or recess."""
    # Rear body and relief length, width W_body, Z z_out_bot..H_body.
    sk = poly_sketch(body, "B2_M_rear", "YZ_Plane",
                     [rect("-body_len", "-lip_t", "z_out_bot", "H_body")])
    pad(body, "B2_M_rear_pad", sk, "W_body", symmetric=True)
    sk = poly_sketch(body, "B2_M_relief", "YZ_Plane",
                     [rect("-(body_len + relief_len)", "-body_len", "z_out_bot", "H_body")])
    pad(body, "B2_M_relief_pad", sk, "W_body", symmetric=True)

    # Bulkhead and socket, width W_out, Z z_out_bot..z_out_top.
    sk = poly_sketch(body, "B2_M_bulkhead", "YZ_Plane",
                     [rect("-lip_t", "0", "z_out_bot", "z_out_top")])
    pad(body, "B2_M_bulkhead_pad", sk, "W_out", symmetric=True)
    sk = poly_sketch(body, "B2_M_socket", "YZ_Plane",
                     [rect("0", "sock_depth", "z_out_bot", "z_out_top")])
    pad(body, "B2_M_socket_pad", sk, "W_out", symmetric=True)


def stage3_cavities(body):
    """Cavity, lip aperture, relief gap, under-tongue recess (YZ sketches, pockets
    symmetric in X, female values mirrored Y -> -Y) and the socket inner (XZ)."""
    sk = poly_sketch(body, "C3_M_cavity", "YZ_Plane",
                     [rect("-body_len", "-lip_t", "floor_t", Z_CAV_TOP)])
    pocket(body, "C3_M_cavity_pocket", sk, "W_cav", symmetric=True)
    sk = poly_sketch(body, "C3_M_lip", "YZ_Plane",
                     [rect("-lip_t", "0", "floor_t + lip_in", Z_CAV_TOP + " - lip_in")])
    pocket(body, "C3_M_lip_pocket", sk, "W_cav", symmetric=True)
    # Relief gap: everything between the two relief walls, full height.
    sk = poly_sketch(body, "C3_M_relief", "YZ_Plane",
                     [rect("-(body_len + relief_len)", "-body_len", "z_out_bot", "H_body")])
    pocket(body, "C3_M_relief_pocket", sk, "W_cav", symmetric=True)
    # Under-tongue recess.
    sk = poly_sketch(body, "C3_M_recess", "YZ_Plane",
                     [rect("-body_len", "-y_t_root", "z_out_bot", "0")])
    pocket(body, "C3_M_recess_pocket", sk, "W_cav", symmetric=True)
    # Socket inner: XZ sketch at Y = 0, cut to +Y over sock_depth.
    sk = poly_sketch(body, "C3_M_socket", "XZ_Plane", [socket_inner_xz()])
    # The XZ sketch normal is -Y; a pocket (not reversed) cuts against it, to +Y.
    pocket(body, "C3_M_socket_pocket", sk, "sock_depth")


def stage4_latches(body):
    """Window through the socket roof; tongue slits, floor removal, tongue hooks and
    nail steps (female values mirrored Y -> -Y)."""
    sk = poly_sketch(body, "L4_M_window", "YZ_Plane",
                     [rect("win_front", "win_rear", "z_sock_top", "z_out_top")])
    pocket(body, "L4_M_window_pocket", sk, "arm_w + win_extra", symmetric=True)
    tongue_features(body, "M", -1)


def stage5_details(body):
    """Tie notches, pin-1 mark, bed chamfer, then the tongue rib. The rib is padded after
    the chamfer: its rib_t (0.5) bed face cannot take two chamfer_bed (0.3) chamfers."""
    tie_notches(body, "M", -1)
    pin_mark(body, "M", -1)
    bed_chamfer(body, "M", "z_out_bot", -1)
    # Tongue rib: female frame Y t_rib_y..+rib_t, mirrored; under the tongue ends, from the
    # bed to the tongue bottoms; rib_gap from each cavity wall.
    sk = poly_sketch(body, "D5_M_tongue_rib", "YZ_Plane",
                     [rect("-(t_rib_y + rib_t)", "-t_rib_y", "z_out_bot", "0")])
    pad(body, "D5_M_tongue_rib_pad", sk, "W_cav - 2*rib_gap", symmetric=True)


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
