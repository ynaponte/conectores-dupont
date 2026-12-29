"""Parameters for the DuPont housings (mm).

PARAMS keys are the plan names. FreeCAD refuses the alias "N" (it is the
unit token Newton), so ALIAS maps a plan name to the spreadsheet alias.
DERIVED formulas use the spreadsheet aliases (ASCII operators).
"""

ALIAS = {"N": "N_ways"}

PARAMS = {
    "N": 4, "pitch": 2.54, "house_w": 2.5, "house_h": 2.5, "house_l": 14.0,
    "pin_len": 6.0, "wire_od": 1.3,
    "clr_x": 0.20, "clr_z": 0.25, "clr_axial": 0.2, "clr_mate": 0.2,
    "wall_side": 1.2, "wall_roof": 1.2, "floor_t": 1.0, "lip_t": 0.8, "lip_in": 0.45,
    "tongue_w": 2.04, "tongue_len": 10.0, "tongue_hook_h": 0.6, "tongue_hook_flat": 0.3,
    "tongue_ramp": 0.9, "tongue_tail": 1.5,
    "tongue_rake": 8.0,   # degrees: the catch face top leans toward the housing
    "body_len": 17.0, "relief_len": 4.0, "tie_w": 2.6, "tie_d": 0.6,
    "nail_l": 0.6, "nail_h": 0.4,
    # Female: longer relief walls, +X wall step behind the socket mouth.
    "relief_len_f": 6.6, "wall_step": 0.4, "wall_step_y": 15.0,
    # Side latch blade, hook, thumb pad and guard.
    "blade_t": 1.2, "blade_gap": 1.6, "blade_end": 18.0, "root_len": 1.0, "root_fillet": 0.5,
    "hook_dist": 10.5, "hook_h": 0.9, "hook_flat": 0.5, "hook_ramp": 1.7, "hook_inset": 0.8,
    "pad_y0": 14.6, "pad_out": 3.4, "pad_ramp": 1.0, "pad_chf": 0.4,
    "ridge_w": 0.5, "ridge_h": 0.4, "ridge_y": 15.7, "ridge_step": 1.1,
    "guard_y0": 18.8, "guard_t": 1.0,
    # Polarization: roof step on the blade side.
    "key_x": 2.0, "key_h": 1.2, "key_cap": 1.0,
    "sock_depth": 14.0, "sock_floor": 1.0, "sock_wall": 1.2, "win_front": 9.0,
    # Break-off tabs: loose plates in the tongue slits, tab_gap from both slit faces,
    # tab_t along the tongue, tab_h across its thickness.
    "tab_n": 4, "tab_t": 1.0, "tab_h": 1.0, "tab_gap": 0.1,
    "mark_size": 1.6, "mark_h": 0.4,
    "mark_yf": 15.0, "mark_ym": 1.0, "mark_insf": 1.18, "mark_insm": 1.98,
}

# Values of the female sheet only. The female prints on its Z 0 face, 0.2 mm layers, no
# supports: its Z levels are multiples of 0.2.
FEMALE = {
    "clr_z": 0.30, "lip_in": 0.40,
    "tongue_w": 1.74,     # slits of pitch - tongue_w = 0.8
}
# Parameters that exist on the female only.
FEMALE_EXTRA = {
    "hook_z0": 0.6,       # the latch hook starts here and grows outward at 45 degrees
    # Compensation of the squashed first layer (elephant foot), two 0.2 layers high.
    "slit_chf": 0.4,      # 45 degree chamfer of the tongue edges on the bed
    "bed_chf": 0.4,       # 45 degree chamfer of the outer edges that enter the socket
}
# Parameters of features that the female does not have: not in its sheet.
MALE_ONLY = {
    "nail_l", "nail_h", "key_x", "key_h", "key_cap", "tab_n", "tab_t", "tab_h", "tab_gap",
    "mark_size", "mark_h", "mark_yf", "mark_ym", "mark_insf", "mark_insm", "mark_len",
    "mark_xf", "mark_xm", "z_key_top", "z_out_top",
}

DERIVED = [
    ("W_cav", "N_ways*pitch + clr_x"),
    ("H_cav", "house_h + clr_z"),
    ("W_body", "W_cav + 2*wall_side"),
    ("H_body", "floor_t + H_cav + wall_roof"),
    ("y_t_catch", "lip_t + house_l + clr_axial"),
    ("y_t_root", "y_t_catch - tongue_len"),
    ("y_t_end", "y_t_catch + tongue_tail"),
    # Axial lean of the raked tongue catch face. tongue_rake is a plain number in
    # degrees; "*1deg" makes the angle unit explicit for tan().
    ("tongue_rake_d", "tongue_hook_h*tan(tongue_rake*1deg)"),
    # Side latch.
    ("x_blade_in", "W_body/2 + blade_gap"),
    ("x_blade_out", "x_blade_in + blade_t"),
    ("y_catch", "root_len + hook_dist"),
    ("win_rear", "y_catch + clr_axial"),
    # Window margin around the hook in Z: the female's free play (clr_mate) plus print
    # tolerance.
    ("win_clr_z", "clr_mate + 0.25"),
    # Socket: not symmetric in X.
    ("x_sock_neg", "-(W_body/2 + clr_mate)"),
    ("x_sock_pos", "x_blade_out + clr_mate"),
    ("x_out_neg", "x_sock_neg - sock_wall"),
    ("x_out_pos", "x_sock_pos + sock_wall"),
    ("W_out", "x_out_pos - x_out_neg"),
    ("z_sock_top", "H_body + clr_mate"),
    ("z_key_top", "H_body + key_h + clr_mate"),
    ("z_out_top", "z_key_top + key_cap"),
    ("z_out_bot", "-clr_mate - sock_floor"),
    ("mark_xf", "-(W_body/2 - mark_insf)"),
    ("mark_xm", "x_out_neg + mark_insm"),
    # Tie notches: Y start on the male (tie_y0) and on the female (tie_y0_f).
    ("tie_y0", "body_len + 0.6"),
    ("tie_y0_f", "body_len + 3.2"),
    # Pin-1 mark: equilateral triangle, side mark_size; its length along Y.
    ("mark_len", "mark_size*sqrt(3)/2"),
]
