# DuPont Multi-Way Housing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make four printable housings (female and male, 4-way and 5-way) with reversible compliant latches.

**Architecture:** Python scripts build each part in FreeCAD as a PartDesign Body. A spreadsheet drives all sketches. Each stage adds new sketches and features, then rebuilds from zero.

**Tech Stack:** FreeCAD 26.3, FreeCAD MCP (`execute_code`, `get_view`), Python, git.

**Spec:** `docs/superpowers/specs/2026-12-04-carcaca-dupont-design.md` (Portuguese). This plan is written in Simplified Technical English (ASD-STE100 as a guide).

## Terms (use only these words)

| Term | Meaning |
|---|---|
| female part | Plug. It holds female-end jumpers. It has the mating arm. |
| male part | Socket. It holds male-end jumpers. It has the window. |
| housing | The original 1-pin DuPont plastic shell, 2.5 × 2.5 × 14.0 mm. |
| tongue | Flexible floor beam that holds one housing. |
| arm | Flexible top beam that locks the female part in the male part. |
| lip | Front stop of the cavity. |
| socket | Front tube of the male part. |
| rib | Thin breakaway support under a free beam end. |

## Global Constraints

- A housing goes into the part complete. Do not model removal of the metal terminal.
- Latches flex the plastic only. No hinges.
- Print: PLA, 0.4 mm nozzle, 0.1 mm layer, floor on the bed.
- Beam root strain must be 2 % or less.
- Latches have no deflection when closed.
- No hard-coded dimension in a sketch. Bind each dimension to the spreadsheet `Params`.
- The orchestrator runs one FreeCAD subagent at a time. One subagent does one task only.
- After each task, STOP. The orchestrator shows views to the user. Wait for approval.
- User messages are in Portuguese. Code, comments and commits can be in English or Portuguese.
- End each commit message with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Review Focus

1. The user tunes `clr_x` after the coupon print. The parts must rebuild and keep latch overlap. (Task 5)
2. The measured pin length is not 6.0 mm. The pin must stay inside the socket and engage 3.0 mm or more. (Task 3)
3. A housing touches the cavity roof. The tongue must still hold it. (Task 4)
4. A wire is thicker than 1.3 mm. The tongue hook must not cut into a 1.3 mm wire; report the limit. (Task 4)
5. The user turns the female part upside down. It must not enter the socket at any height. (Task 3)

## Coordinate System (mated position, both parts)

- X: width. X = 0 is the center. Pin 1 is at −X.
- Y: mating axis. Y = 0 is the front face of the female part and the bottom of the socket.
- Z: height. Z = 0 is the bottom face of the female part. The arm is at +Z.
- The female part is at Y ≥ 0. The male cavity is at Y < 0. The socket is at Y 0 to 12.5.
- Sketch on `XZ_Plane`: local (x, y) = global (X, Z). The sketch normal is −Y.
- Sketch on `YZ_Plane`: local (x, y) = global (Y, Z). The sketch normal is +X.
- Before you draw, confirm the two plane mappings: put a test point on a sketch on each plane and print its global coordinates. Remove the test sketches.
- After each pad or pocket, check the bounding box. The pad direction is easy to get wrong.

## Parameters (`Params` spreadsheet, aliases, mm)

```
N=4  pitch=2.54  house_w=2.5  house_h=2.5  house_l=14.0  pin_len=6.0  wire_od=1.3
clr_x=0.20  clr_z=0.25  clr_axial=0.2  clr_mate=0.2
wall_side=1.2  wall_roof=1.2  floor_t=1.0  lip_t=0.8  lip_in=0.45
tongue_w=2.04  tongue_len=10.0  tongue_hook_h=0.6  tongue_hook_flat=0.3  tongue_ramp=0.9  tongue_tail=1.5
body_len=17.0  relief_len=4.0  tie_w=2.6  tie_d=0.6
arm_w=5.0  arm_t=1.0  arm_gap=2.0  root_len=1.0  arm_free=16.0
hook_dist=9.0  hook_h=0.9  hook_flat=0.5  hook_ramp=1.7  pad_start=13.5  pad_h=0.4
fin_gap=0.5  fin_t=1.0  fin_end_y=12.8  tongue_rake=8 (degrees)
sock_depth=12.5  sock_floor=1.0  sock_wall=1.2  sock_roof=1.2
win_front=7.6  win_rear=10.2  win_extra=0.6
rib_t=0.4  chamfer_bed=0.3  mark_size=1.6  mark_h=0.4
pad_len=0.8  pad_step=1.8  nail_l=0.6  nail_h=0.4  root_fillet=0.5  rib_gap=0.5
mark_yf=13.5  mark_ym=1.0  mark_insf=1.18  mark_insm=1.98
```

Derived cells (spreadsheet formulas):

| Alias | Formula | N=4 | N=5 |
|---|---|---|---|
| W_cav | N·pitch + clr_x | 10.36 | 12.90 |
| H_cav | house_h + clr_z | 2.75 | 2.75 |
| W_body | W_cav + 2·wall_side | 12.76 | 15.30 |
| H_body | floor_t + H_cav + wall_roof | 4.95 | 4.95 |
| z_arm_bot | H_body + arm_gap | 6.95 | 6.95 |
| z_arm_top | z_arm_bot + arm_t | 7.95 | 7.95 |
| y_arm_catch | root_len + hook_dist | 10.0 | 10.0 |
| y_arm_end | root_len + arm_free | 17.0 | 17.0 |
| y_t_catch | lip_t + house_l + clr_axial | 15.0 | 15.0 |
| y_t_root | y_t_catch − tongue_len | 5.0 | 5.0 |
| y_t_end | y_t_catch + tongue_tail | 16.5 | 16.5 |
| fin_half | arm_w/2 + fin_gap + fin_t | 4.0 | 4.0 |
| z_out_bot | −clr_mate − sock_floor | −1.2 | −1.2 |
| z_sock_top | z_arm_top + clr_mate | 8.15 | 8.15 |
| z_out_top | z_sock_top + sock_roof | 9.35 | 9.35 |
| W_out | W_body + 2·(clr_mate + sock_wall) | 15.56 | 18.10 |
| mark_xf | −(W_body/2 − mark_insf) | −5.2 | −6.47 |
| mark_xm | −(W_out/2 − mark_insm) | −5.8 | −7.07 |
| arm_rib_y | y_arm_end − 0.5 | 16.5 | 16.5 |
| t_rib_y | y_t_catch + nail_h | 15.4 | 15.4 |
| tie_y0 | body_len + 1.0 | 18.0 | 18.0 |
| x_sock_top | max(fin_half + clr_mate, W_body/2 + clr_mate − (z_sock_top − H_body − clr_mate)) | 4.2 | 4.85 |

The numbers in "Geometry" are values for reference. In sketches, use the aliases. If a value has no alias, add one and report it.

## Geometry

### Female part

- Body: X ±W_body/2, Y 0 to body_len, Z 0 to H_body.
- Cavity: X ±W_cav/2, Z floor_t to floor_t+H_cav, Y lip_t to body_len.
- Lip aperture, Y 0 to lip_t: X ±W_cav/2, Z floor_t+lip_in to floor_t+H_cav−lip_in.
- Relief walls: Y body_len to body_len+relief_len, X from ±W_cav/2 to ±W_body/2, Z 0 to H_body.
- Tie notches: in each relief wall, top and bottom, depth tie_d, width tie_w, Y 18.0 to 20.6.
- Root block: X ±arm_w/2, Y 0 to root_len, Z H_body to z_arm_top.
- Arm: X ±arm_w/2, Y root_len to y_arm_end, Z z_arm_bot to z_arm_top.
- Arm hook, YZ points: (y_arm_catch−hook_flat−hook_ramp, z_arm_top) → (y_arm_catch−hook_flat, z_arm_top+hook_h) → (y_arm_catch, z_arm_top+hook_h) → (y_arm_catch, z_arm_top).
- Pad: two ridges, pad_h high, 0.8 long, at Y pad_start and pad_start+1.8. Width arm_w.
- Fins: |X| from fin_half−fin_t to fin_half. Z from H_body to z_arm_top, Y 0 to fin_end_y. No fin material behind fin_end_y: nothing stands beside the thumb pad.
- Tongue slits: N+1 slits, width pitch−tongue_w, center X = (k − N/2)·pitch for k = 0..N. Y y_t_root to y_t_end. Z 0 to floor_t.
- Floor removal: Y y_t_end to body_len, full cavity width, Z 0 to floor_t.
- Tongue hooks (N), width tongue_w, center X = (i − (N−1)/2)·pitch. The catch face is raked by tongue_rake so that its top leans toward the housing (d = tongue_hook_h·tan(tongue_rake)). YZ points: (y_t_catch, floor_t) → (y_t_catch−d, floor_t+tongue_hook_h) → (y_t_catch+tongue_hook_flat, floor_t+tongue_hook_h) → (y_t_catch+tongue_hook_flat+tongue_ramp, floor_t).
- Nail step: under each tongue end, Y y_t_end−0.6 to y_t_end, Z 0 to 0.4, removed.
- Arm rib: X ±arm_w/2, Y 16.5 to 16.5+rib_t, Z H_body to z_arm_bot.

### Male part

- Cavity, lip, relief walls, notches, slits, tongues, hooks and nail steps: mirror the female values in Y (Y → −Y). The lip is at Y −lip_t to 0. Z positions are the same as the female part.
- Rear body: X ±W_body/2, Y −body_len to −lip_t, Z z_out_bot to H_body.
- Bulkhead: X ±W_out/2, Y −lip_t to 0, Z z_out_bot to z_out_top, with the lip aperture.
- Under-tongue recess: X ±W_cav/2, Y −body_len to −y_t_root, Z z_out_bot to 0, removed. The relief walls also go down to z_out_bot.
- Socket outer: X ±W_out/2, Z z_out_bot to z_out_top, Y 0 to sock_depth.
- Socket inner, lower: X ±(W_body/2+clr_mate), Z −clr_mate to H_body+clr_mate.
- Socket inner, upper: no flat shoulder (it would print as an unsupported overhang). One sloped edge, 45° or steeper, goes from (±(W_body/2+clr_mate), H_body+clr_mate) to (±x_sock_top, z_sock_top). The inner profile is one 6-vertex loop.
- Window: X ±(arm_w+win_extra)/2, Y win_front to win_rear, through the socket roof.
- Tongue rib (in front of the nail step, it must touch the tongues): Y −15.8 to −15.8+rib_t, Z z_out_bot to 0, X ±(W_cav/2−0.5).

## Files

```
cad/scripts/dupont/__init__.py   empty
cad/scripts/dupont/params.py     PARAMS: dict[str, float]; DERIVED: list[tuple[str, str]]
cad/scripts/dupont/lib.py        FreeCAD helpers
cad/scripts/dupont/female.py     build(doc, stage: int) -> body
cad/scripts/dupont/male.py       build(doc, stage: int) -> body
cad/scripts/dupont/coupon.py     build(doc, clr: float) -> body      (Task 5)
cad/scripts/dupont/checks.py     stage1(f, m) ... stage6(f, m)
cad/scripts/dupont/run.py        main(stage: int, n: int = 4, overrides: dict | None = None, save: bool = True) -> tuple[doc, doc]
cad/dupont_{n}v_{female|male}.FCStd
stl/                             Task 6
```

## How to Run

Call the MCP tool `execute_code` with this code. Change the arguments of `main`.

```python
import sys
p = r"<pasta-do-repositorio>\cad\scripts"
if p not in sys.path: sys.path.insert(0, p)
for m in [m for m in sys.modules if m.split(".")[0] == "dupont"]: del sys.modules[m]
from dupont import run
run.main(stage=1, n=4)
```

Pass: the output ends with `STAGE <k> N=<n> PASS`. Fail: an `AssertionError`.

## Subagent Report (each task)

Return only: check output, object names created, `FullyConstrained` state of each new sketch, saved paths, and each deviation from this plan. Do not change a parameter value to make a check pass. Report the conflict.

---

### Task 1: Scaffold and Critical-View Sketches (stage 1)

**Files:** Create all files in `cad/scripts/dupont/` except `coupon.py`.

**Interfaces — Produces:**
- `lib.new_doc(name: str)` — close a document with this name, then create it.
- `lib.params_sheet(doc, overrides: dict | None)` — create `Params` from `PARAMS` and `DERIVED`.
- `lib.poly_sketch(body, name: str, plane: str, loops: list[list[tuple[str, str]]], construction: list | None = None)` — each vertex is two spreadsheet expressions. Constrain each vertex from the origin. For a literal `"0"` use point-on-axis. Result: fully constrained.
- `lib.val(doc, alias: str) -> float`
- `lib.shape(doc) -> Part.Shape` (shape of `Body`); `lib.inside(shape, vector) -> bool` (`shape.isInside(vector, 1e-6, True)`)
- `lib.width_x(doc, sketch)`, `lib.zmax(doc, sketch)`, `lib.ymin(doc, sketch)`, `lib.ymax(doc, sketch) -> float` (global bounding box, construction lines excluded)
- Document names `dupont_{n}v_female` and `dupont_{n}v_male`; body name `Body`.

Stage 1 makes sketches only. Do not make a pad.

Sketches (each shows the section from "Geometry"; draw the 14 mm housing as construction lines in the longitudinal views):

| Part | Name | Plane | Content |
|---|---|---|---|
| female | `S1_F_front` | XZ | body, cavity, lip aperture, arm, fins |
| female | `S1_F_arm` | YZ | root block, arm, hook, pad, body roof |
| female | `S1_F_tongue` | YZ | floor, tongue, hook, lip, housing |
| male | `S1_M_front` | XZ | socket outer, lower inner, channel (inner is one T-shaped loop) |
| male | `S1_M_window` | YZ | socket roof, window, socket floor, bulkhead |
| male | `S1_M_tongue` | YZ | floor, tongue, hook, lip, recess, housing |

- [ ] **Step 1: Write `checks.stage1`**

```python
def stage1(f, m):
    names = {f: ["S1_F_front","S1_F_arm","S1_F_tongue"], m: ["S1_M_front","S1_M_window","S1_M_tongue"]}
    for doc, ns in names.items():
        for n in ns:
            s = doc.getObject(n); assert s is not None, n
            assert s.solve() == 0 and s.FullyConstrained, n
    N = val(f, "N")
    assert close(width_x(f, "S1_F_front"), N*2.54 + 0.20 + 2.4)
    assert close(width_x(m, "S1_M_front"), N*2.54 + 0.20 + 2.4 + 2.8)
    assert close(zmax(f, "S1_F_arm"), 8.85)
    assert close(ymin(f, "S1_F_arm"), 0) and close(ymax(f, "S1_F_arm"), 17)
    assert close(ymin(m, "S1_M_window"), -0.8) and close(ymax(m, "S1_M_window"), 12.5)
    assert ymax(m, "S1_M_tongue") <= 1e-3
```
`close(a, b)` is `abs(a-b) < 1e-3`.

- [ ] **Step 2:** Run stage 1. Expected: FAIL (sketches do not exist).
- [ ] **Step 3:** Write `params.py`, `lib.py`, `run.py`, and the stage 1 sketches.
- [ ] **Step 4:** Run stage 1 with `n=4`, then with `n=5, save=False`. Expected: PASS both.
- [ ] **Step 5:** Commit `cad/`. Message: `feat: stage 1 critical-view sketches`.
- [ ] **Step 6: STOP.** Orchestrator shows each sketch (Front view for XZ, Right view for YZ). Wait for the user.

### Task 2: Blocking (stage 2)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

**Interfaces — Produces:** `build(doc, stage)` keeps stage 1 sketches and adds `B2_*` sketches and pads.

First add the stage 1 sketch `S1_F_fin` (YZ): the stepped fin profile, with the body roof and the arm outline as construction lines. `checks.stage1` asserts that it is fully constrained, with Y 0 to 17 and zmax 7.95.

Blocking is outer volumes only: female body, relief length, root block, arm, and the fins with their step (the step is part of blocking). Male rear body, bulkhead and socket as solid prisms. No cavity, hook, slit or window.

- [ ] **Step 1: Write `checks.stage2`**

```python
def stage2(f, m):
    for d in (f, m):
        s = shape(d); assert s.isValid() and len(s.Solids) == 1
    W = val(f,"W_body"); bf = shape(f).BoundBox; bm = shape(m).BoundBox
    assert close(bf.XLength, W) and close(bf.YMin, 0) and close(bf.YMax, 21) and close(bf.ZMin, 0) and close(bf.ZMax, 7.95)
    assert close(bm.XLength, val(m,"W_out")) and close(bm.YMin, -21) and close(bm.YMax, 12.5)
    assert close(bm.ZMin, -1.2) and close(bm.ZMax, 9.35)
    assert inside(shape(f), V(3.5, 6.0, 7.5))            # fin, inside the socket
    assert not inside(shape(f), V(3.5, 15.0, 7.5))       # fin lowered at the pad
    assert inside(shape(f), V(3.5, 15.0, 6.5))
```

- [ ] **Step 2:** Run stage 2. Expected: FAIL.
- [ ] **Step 3:** Add the blocking sketches and pads. At stage 2, relief length is a solid prism.
- [ ] **Step 4:** Run stage 2 for `n=4` and `n=5` (`save=False`). Expected: PASS.
- [ ] **Step 5:** Commit. Message: `feat: stage 2 blocking`.
- [ ] **Step 6: STOP.** Show isometric views of both parts. Wait for the user.

### Task 3: Cavities, Lips and Socket (stage 3)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

**Interfaces — Produces:** `checks.housings(doc, sign: int, dy=0.0, dz=0.0) -> list[Part.Shape]` — N boxes house_w × house_l × house_h, seated on the lip, floor at Z floor_t. `sign` is +1 female, −1 male. `dy` moves a box away from the lip.

Add `C3_*` sketches: cavity, lip aperture, relief gap between the walls, socket inner T, male under-tongue recess.

- [ ] **Step 1: Write `checks.stage3`**

```python
def stage3(f, m):
    sf, sm = shape(f), shape(m)
    for s in (sf, sm): assert s.isValid() and len(s.Solids) == 1
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        for h in housings(d, sg):
            assert s.common(h).Volume < 1e-6
        for h in housings(d, sg, dy=-0.3):          # into the lip
            assert s.common(h).Volume > 0.01
    assert sf.common(sm).Volume < 1e-6              # mated, no interference
    for i in range(-32, 33):                        # Review Focus 5
        flipped = sf.copy(); flipped.rotate(V(0,0,4), V(0,1,0), 180); flipped.translate(V(0,0,i*0.25))
        assert flipped.common(sm).Volume > 1.0, i
    for pin in (5.5, 6.0, 6.5):                     # Review Focus 2
        lip, ax = val(f,"lip_t"), val(f,"clr_axial")
        assert pin - lip <= val(m,"sock_depth") - 3.0
        assert pin - 2*lip - 3*ax >= 3.0
```

- [ ] **Step 2:** Run stage 3. Expected: FAIL.
- [ ] **Step 3:** Add the pockets.
- [ ] **Step 4:** Run stage 3 for `n=4` and `n=5` (`save=False`). Expected: PASS.
- [ ] **Step 5:** Commit. Message: `feat: stage 3 cavities and socket`.
- [ ] **Step 6: STOP.** Show isometric views, a section at X = 0 of the mated pair, and a front view. Wait for the user.

### Task 4: Latches (stage 4)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

Add `L4_*` sketches: arm hook, pad ridges, window, tongue slits, floor removal, tongue hooks, nail steps. Add a 0.5 mm fillet or 45° chamfer at the arm root (lower corner). If a fillet breaks a check, report it.

- [ ] **Step 1: Write `checks.stage4`** (start with `stage3(f, m)`)

```python
    for d, s, sg in ((f,sf,1),(m,sm,-1)):
        for dz in (0.0, val(d,"clr_z")):                     # Review Focus 3
            for h in housings(d, sg, dy=0.6, dz=dz):
                assert s.common(h).Volume > 0.01
    pulled = sf.copy(); pulled.translate(V(0,0.1,0)); assert pulled.common(sm).Volume < 1e-6
    pulled = sf.copy(); pulled.translate(V(0,0.5,0)); assert pulled.common(sm).Volume > 0.05
    p = lambda a: val(f, a)
    assert p("tongue_hook_h") - p("clr_z") >= 0.35 - 1e-9
    assert 1.5*p("arm_t")*p("hook_h")/p("hook_dist")**2 <= 0.020
    assert 1.5*1.0*(p("tongue_hook_h")+0.1)/p("tongue_len")**2 <= 0.020
    assert p("z_arm_top") + p("hook_h") - p("z_sock_top") >= 0.7 - 1e-9
    wire_gap = (p("house_h") - p("wire_od"))/2              # Review Focus 4
    assert p("tongue_hook_h") <= wire_gap + 1e-9
    print("max wire OD without hook contact:", p("house_h") - 2*p("tongue_hook_h"))
```
Also assert `close(shape(f).BoundBox.ZMax, 8.85)`.

- [ ] **Step 2:** Run stage 4. Expected: FAIL.
- [ ] **Step 3:** Add the latch features. The female part and the male part must each stay one solid.
- [ ] **Step 4:** Run stage 4 for `n=4` and `n=5` (`save=False`). Expected: PASS.
- [ ] **Step 5:** Commit. Message: `feat: stage 4 compliant latches`.
- [ ] **Step 6: STOP.** Show: arm section at X = 0 (mated), tongue section at the first via, bottom view. Ask the user if the thumb can reach the pad between the fins. Wait.

### Task 5: Details and Coupon (stage 5)

**Files:** Modify `female.py`, `male.py`, `checks.py`, `run.py`. Create `coupon.py`.

**Interfaces — Produces:** `coupon.build(doc, clr)` — female body only (no arm, no fins), `N=5` (the widest roof bridge), `clr_x=clr`, `clr_z` unchanged, with 1, 2 or 3 notches for clr 0.15, 0.25, 0.35. `run.coupons()` saves `cad/coupon.FCStd` with three bodies.

Add `D5_*` sketches:
- Tie notches.
- Arm rib (Y from arm_rib_y) and tongue rib (female frame Y from t_rib_y, mirrored on the male).
- Pin-1 mark: triangle, side mark_size, height mark_h. Female: on the body top, X center mark_xf, Y from mark_yf. Male: on the socket roof, X center mark_xm, Y from mark_ym.
- Bed chamfer chamfer_bed on bottom edges (female Z = 0, male Z = z_out_bot), slit edges included. If a chamfer fails, report the edges. Do not skip it silently.

**Latch coupon (user request):** `coupon.build_latch()` makes a short mating pair with `N=4` (with N=2 the fins are wider than the body): the female part at stage 5 (it needs the arm rib to print), and the male part at stage 5 with all material at Y < −3.0 removed. `run.coupons()` also saves `cad/coupon_latch_female.FCStd` and `cad/coupon_latch_male.FCStd`. Checks: each is one valid solid; mated interference is zero; the female moved 0.5 in +Y interferes.

- [ ] **Step 0:** In `checks.stage1`, compute the expected widths from `Params` (N, pitch, clr_x, wall_side, clr_mate, sock_wall), not from literals. Without this, the override test fails.

- [ ] **Step 0b (check policy):** `run.main` runs earlier checks on the final documents. Make each earlier check stay true, or run it on the tip feature of its own stage. The tongue rib is inside the stage 4 "male recess" empty probe, the bed chamfer changes the "full beam" probes, and the male mark raises ZMax. Do not delete an invariant: add a whole-body bounding box check for each part at stage 5.
- [ ] **Step 0c (ramp probes):** add point probes 0.05 on each side of the sloped face of the arm hook and of one tongue hook on each part.

- [ ] **Step 1: Write `checks.stage5`** (start with `stage4(f, m)`)

```python
    assert close(shape(m).BoundBox.ZMax, 9.35 + 0.4)
    assert inside(shape(f), V(0, 16.7, 6.0))           # arm rib present
    assert inside(shape(m), V(0, -15.6, -0.6))         # tongue rib present
    assert not inside(shape(m), V(val(m,"W_cav")/2 - 0.2, -15.6, -0.6))   # gap rib to wall
    for clr in (0.15, 0.35):                           # Review Focus 1
        f2, m2 = run.main(stage=4, n=int(val(f,"N")), overrides={"clr_x":clr}, save=False)   # clr_z stays 0.25
```
`run.main` runs `stage4` on `f2`, `m2`, so a failed overlap raises. With `overrides`, `run.main` adds the suffix `_tmp` to the document names. Close these documents after the check. Import `run` inside `stage5` to prevent a circular import. `clr_z` above 0.25 breaks the 0.35 tongue overlap: do not vary it.

- [ ] **Step 2:** Run stage 5. Expected: FAIL.
- [ ] **Step 3:** Add the details and the coupon.
- [ ] **Step 4:** Run stage 5 for `n=4`, then `run.coupons()`. Expected: PASS; three valid coupon bodies.
- [ ] **Step 5:** Commit. Message: `feat: stage 5 details and tolerance coupon`.
- [ ] **Step 6: STOP.** Show both parts and the coupon. Ask the user to print the coupon and report the best clearance. Wait.

### Task 6: Variants, Verification, Export (stage 6)

**Files:** Modify `run.py`, `checks.py`. Create `stl/`, `README.md` (Portuguese).

**Interfaces — Produces:** `run.export()` — build stage 6 for N=4 and N=5, write `stl/dupont_{n}v_{female|male}.stl`, `stl/coupon.stl` and `stl/coupon_latch_{female|male}.stl`, each moved so that ZMin = 0.

- [ ] **Step 1: Write `checks.stage6`:** `stage5(f, m)`, then for each exported mesh assert `mesh.isSolid()`, `not mesh.hasNonManifolds()`, and `abs(mesh.BoundBox.ZMin) < 1e-3`. Use linear deflection 0.01 mm.
- [ ] **Step 2:** Run `run.export()`. Expected: FAIL.
- [ ] **Step 3:** Write `export()` and `README.md`. README content: parts list, print settings (PLA, 0.4/0.1, floor on bed, no supports, remove ribs), assembly, release, pin-1 order for I2C, and limits (not tested for cycles or pull force; not sealed).
- [ ] **Step 4:** Run `run.export()`. Expected: PASS for N=4 and N=5; seven STL files.
- [ ] **Step 5:** Commit. Message: `feat: stage 6 variants and STL export`.
- [ ] **Step 6: STOP.** Show the four parts. Report the measured bounding boxes. Wait for the user.
