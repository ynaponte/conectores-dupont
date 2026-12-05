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
    "arm_w": 5.0, "arm_t": 1.0, "arm_gap": 2.0, "root_len": 1.0, "arm_free": 16.0,
    "hook_dist": 9.0, "hook_h": 0.9, "hook_flat": 0.5, "hook_ramp": 1.7,
    "pad_start": 13.5, "pad_h": 0.4,
    "fin_gap": 0.5, "fin_t": 1.0, "fin_end_y": 12.8,
    "sock_depth": 12.5, "sock_floor": 1.0, "sock_wall": 1.2, "sock_roof": 1.2,
    "win_front": 7.6, "win_rear": 10.2, "win_extra": 0.6,
    "rib_t": 0.5,   # controller ruling (Task 5 fix): a 0.4 rib is one nozzle line
    "chamfer_bed": 0.3, "mark_size": 1.6, "mark_h": 0.4,
    "pad_len": 0.8, "pad_step": 1.8, "nail_l": 0.6, "nail_h": 0.4,
    "root_fillet": 0.5, "rib_gap": 0.5,
    "mark_yf": 13.5, "mark_ym": 1.0, "mark_insf": 1.18, "mark_insm": 1.98,
}

DERIVED = [
    ("W_cav", "N_ways*pitch + clr_x"),
    ("H_cav", "house_h + clr_z"),
    ("W_body", "W_cav + 2*wall_side"),
    ("H_body", "floor_t + H_cav + wall_roof"),
    ("z_arm_bot", "H_body + arm_gap"),
    ("z_arm_top", "z_arm_bot + arm_t"),
    ("y_arm_catch", "root_len + hook_dist"),
    ("y_arm_end", "root_len + arm_free"),
    ("y_t_catch", "lip_t + house_l + clr_axial"),
    ("y_t_root", "y_t_catch - tongue_len"),
    ("y_t_end", "y_t_catch + tongue_tail"),
    # Axial lean of the raked tongue catch face. tongue_rake is a plain number in
    # degrees; "*1deg" makes the angle unit explicit for tan().
    ("tongue_rake_d", "tongue_hook_h*tan(tongue_rake*1deg)"),
    ("fin_half", "arm_w/2 + fin_gap + fin_t"),
    ("z_out_bot", "-clr_mate - sock_floor"),
    ("z_sock_top", "z_arm_top + clr_mate"),
    ("z_out_top", "z_sock_top + sock_roof"),
    # Top half-width of the socket inner loop: the shoulder slopes at 45 deg or steeper.
    ("x_sock_top", "max(fin_half + clr_mate, W_body/2 + clr_mate - (z_sock_top - H_body - clr_mate))"),
    ("W_out", "W_body + 2*(clr_mate + sock_wall)"),
    ("mark_xf", "-(W_body/2 - mark_insf)"),
    ("mark_xm", "-(W_out/2 - mark_insm)"),
    ("arm_rib_y", "y_arm_end - 0.5"),
    ("t_rib_y", "y_t_catch + nail_h"),
    # Controller ruling (Task 5 fix): notch Y 17.6..20.2, strip behind it 0.8 long.
    ("tie_y0", "body_len + 0.6"),
    # Pin-1 mark: equilateral triangle, side mark_size; its length along Y.
    ("mark_len", "mark_size*sqrt(3)/2"),
]

# Coupon-only values (Task 5). They are added only to the coupon Params sheets.
COUPON_PARAMS = {
    "cpn_gap": 6.0,          # X gap between the tolerance coupon bodies in coupon.FCStd
    "cpn_notch_w": 0.8,      # ID notch: length along Y
    "cpn_notch_d": 0.6,      # ID notch: depth into the +X wall top (X and Z)
    "cpn_notch_step": 1.6,   # ID notch: Y pitch
    "cpn_notch_y0": 2.0,     # ID notch: Y of the first notch
    "latch_cut": 3.0,        # latch coupon: male material at Y < -latch_cut is removed
}
