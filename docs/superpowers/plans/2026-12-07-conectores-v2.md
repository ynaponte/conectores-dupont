# DuPont Housing Version 2 Implementation Plan

> **Names swapped on 2026-12-28.** This document predates the swap: its "female" is now the male (plug, with the latch) and its "male" is now the female (socket).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

## Resumo para aprovação (PT)

**Por quê:** a V1 não imprime (suportes presos dentro da peça). A V2 usa a trava lateral proposta pelo subagente.

**Decisões suas**
- Trava lateral na fêmea; soltura acidental não é preocupação.
- Impressão girada 45° no eixo do comprimento. **O modelo e os arquivos do FreeCAD não são girados.**
- 4 tabs destacáveis por fenda das linguetas, igualmente espaçadas, normais ao comprimento.
- Fenda da trava: suporte do fatiador. Aderência: brim.
- Desenvolvimento com subagentes; parada para sua aprovação ao fim de cada tarefa. Nada de 5 vias.

**Decisões minhas (corrija se discordar)**
- Linguetas finas de 1,0 mm nas duas peças, como na V1. A "pá" grossa do macho não entra.
- **Sentido do giro:** o lado do pino 1 (−X, oposto à trava) vai para baixo, com o piso voltado para a mesa. No outro sentido, a fêmea apoiaria só no botão do polegar.
- Tabs nas 5 fendas (inclusive junto às paredes), 0,5 × 0,4 mm, na face do piso.
- **Macho, duas correções para o giro:** a traseira cresce 1,4 mm no lado −X, para encostar na mesa em todo o comprimento; e sai a saia sob a parede +X, que começaria no ar.
- **Paredes traseiras +X (alívio de tração)** começam no ar (6,6 mm na fêmea, 4 mm no macho). Recomendo suporte do fatiador, como na trava: o vão é aberto. Se preferir tabs ali, diga.
- Uma verificação nova procura quinas que começariam no ar a 45°. Ela só lê o modelo, sem girá-lo.
- Polarização nova: **degrau** de 1,2 mm no teto da fêmea, do lado da trava, com o mesmo degrau no teto do bocal. Fêmea invertida interfere 0,8 mm. (Ajuste pós-aprovação: a nervura com canal criaria uma quina no ar.)
- Saem os chanfros de mesa (o piso não toca a mesa a 45°) e os corpos de prova.
- Tag `v1` na `main`. Na branch V2 apago `cad/coupon*.FCStd` e `stl/coupon*.stl` (continuam na tag).

**Tamanho (aprox.):** macho 18,4 × 8,6 × 35 mm; fêmea 19,4 × 6,2 × 23,6 mm.

**Só a impressão confirma:** se as tabs quebram (as próximas da raiz podem exigir lâmina fina pela fenda) e a força das travas. No fatiador, o limiar de suporte precisa ficar **abaixo de 45°**, senão ele preenche a cavidade.

---

**Goal:** Make version 2 of the 4-way housing (female and male) that prints rolled 45° about its length.

**Architecture:** Change the existing Python build scripts in `cad/scripts/dupont/` in place on a new branch. A spreadsheet drives all sketches. Each stage adds sketches and features, then rebuilds from zero.

**Tech Stack:** FreeCAD 26.3, FreeCAD MCP (`execute_code`, `get_view`), Python, git.

**Spec:** the section "Resumo para aprovação" and "Geometry" of this document.

## Global Constraints

- Frame (unchanged from V1): X width (pin 1 at −X), Y mating axis (0 = female front face), Z height.
- **Do not rotate any model, sketch or file by 45°.** The roll is a slicer step only.
- Print attitude for design: roll 45° so that −X is down and the floor faces the bed. "Down" is then −X and −Z. Slicer support is accepted only in the latch slot and under the +X relief walls.
- A housing goes in complete (2.5 × 2.5 × 14.0). Latches flex the plastic only. No hinges.
- PLA, 0.4 mm nozzle, 0.1 mm layer. Root strain ≤ 2 %.
- No hard-coded dimension in a sketch. Bind each one to the `Params` sheet.
- Build and check N=4 only. Do no 5-way work.
- Never open, change or commit `printable/` or `cad/view_t.FCStd`.
- One FreeCAD subagent at a time. After each task STOP: the orchestrator shows views to the user and waits.
- Commit on `feat/conectores-v2`. End messages with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Review Focus

1. The female is turned 180° **and moved sideways** → it cannot go 3 mm into the socket. (Task 3)
2. Polarization must hold with the flexible blade ignored. (Task 3)
3. The thumb pushes the blade to release → the blade travels free and the pad does not touch the socket. (Task 4)
4. The user tunes `clr_x` (0.15 / 0.35) → both parts rebuild; latch overlap and tabs stay correct. (Task 5)
5. Pin length is 5.5 to 6.5 → the pin stays in the socket and engages ≥ 3.0. (Task 3)

## Geometry

### Parameters

Keep the V1 values for: N, pitch, house_*, pin_len, wire_od, clr_*, wall_*, floor_t, lip_*, tongue_*, body_len 17, relief_len 4, tie_w, tie_d, root_len 1, root_fillet 0.5, nail_*, mark_size, mark_h, mark_ym, mark_insf, mark_insm, sock_floor, sock_wall.

Delete: arm_*, fin_*, pad_start, pad_h, pad_len, pad_step, win_extra, chamfer_bed, sock_roof and their derived cells.

New or changed:

```
sock_depth=14.0   relief_len_f=6.6   wall_step=0.4   wall_step_y=15.0
blade_t=1.2  blade_gap=1.6  blade_end=18.0  hook_dist=10.5  hook_h=0.9  hook_flat=0.5  hook_ramp=1.7  hook_inset=0.8
pad_y0=14.6  pad_out=3.4  pad_ramp=1.0  pad_chf=0.4  ridge_w=0.5  ridge_h=0.4  ridge_y=15.7  ridge_step=1.1
guard_y0=18.8  guard_t=1.0
key_x=2.0  key_h=1.2  key_cap=1.0
win_front=9.0  mark_yf=15.0
tab_n=4  tab_t=0.5  tab_h=0.4
```

| Derived | Formula | Value |
|---|---|---|
| x_blade_in | W_body/2 + blade_gap | 7.98 |
| x_blade_out | x_blade_in + blade_t | 9.18 |
| y_catch | root_len + hook_dist | 11.5 |
| win_rear | y_catch + clr_axial | 11.7 |
| x_sock_neg | −(W_body/2 + clr_mate) | −6.58 |
| x_sock_pos | x_blade_out + clr_mate | 9.38 |
| x_out_neg / x_out_pos | x_sock_neg − sock_wall / x_sock_pos + sock_wall | −7.78 / 10.58 |
| z_sock_top | H_body + clr_mate | 5.15 |
| z_key_top | H_body + key_h + clr_mate | 6.35 |
| z_out_top | z_key_top + key_cap | 7.35 |
| z_out_bot | −clr_mate − sock_floor | −1.2 |
| tie_y0 / tie_y0_f | body_len + 0.6 / body_len + 3.2 | 17.6 / 20.2 |

### Female

- Body, cavity, lip, tongues, hooks, nail steps: as V1.
- Relief walls: Y body_len to body_len+relief_len_f.
- +X wall: from Y wall_step_y to the rear end, remove wall_step from the outer face (full height).
- Blade: X x_blade_in to x_blade_out, Y 0 to blade_end, Z 0 to H_body. Root block: X W_body/2 to x_blade_in, Y 0 to root_len. Concave fillet root_fillet at (x_blade_in, root_len).
- Hook: on the blade +X face, Z hook_inset to H_body−hook_inset. XY points: (x_blade_out, y_catch−hook_flat−hook_ramp) → (x_blade_out+hook_h, y_catch−hook_flat) → (x_blade_out+hook_h, y_catch) → (x_blade_out, y_catch).
- Thumb pad, Z 0 to H_body, XY points (x = x_blade_out): (x, pad_y0) → (x+pad_out, pad_y0+pad_ramp) → (x+pad_out, blade_end−pad_chf) → (x+pad_out−pad_chf, blade_end) → (x, blade_end), with pad_ramp=1.0, pad_chf=0.4. Two ridges ridge_w (along Y) × ridge_h on the pad face, at Y ridge_y and ridge_y+ridge_step.
- Guard: X W_body/2−wall_step to x_blade_out, Y guard_y0 to guard_y0+guard_t, Z 0 to H_body.
- Key step: X key_x to W_body/2, Y 0 to sock_depth, Z H_body to H_body+key_h (the roof is higher on the blade side).
- Pin-1 mark: as V1, Y from mark_yf. Tie notches: both walls, top and bottom, Y from tie_y0_f.

### Male

- Cavity, lip, tongues (1.0 thick): as V1.
- Rear body and −X relief wall: the −X outer face is at x_out_neg (not −W_body/2). +X face: W_body/2, as V1.
- Recess under the tongues: Y −(body_len+relief_len) to −y_t_root, Z z_out_bot to 0, X −W_cav/2 to **+W_body/2** (no skirt on +X). So the +X relief wall is Z 0 to H_body.
- Tie notches: as V1, but the bottom notch of the +X wall is at Z 0 to tie_d.
- Bulkhead (Y −lip_t to 0) and socket (Y 0 to sock_depth): outer X x_out_neg to x_out_pos, Z z_out_bot to z_out_top. Not symmetric in X.
- Socket inner, one 6-vertex XZ loop: (x_sock_neg, −clr_mate) → (x_sock_pos, −clr_mate) → (x_sock_pos, z_key_top) → (key_x−clr_mate, z_key_top) → (key_x−clr_mate, z_sock_top) → (x_sock_neg, z_sock_top). No groove: a groove would leave a corner that starts in mid-air.
- Window: through the +X socket wall, Y win_front to win_rear, Z hook_inset−clr_axial to H_body−hook_inset+clr_axial.
- Pin-1 mark: on the socket roof, as V1.

### Tabs (both parts)

- In each of the N+1 tongue slits, tab_n tabs. Tab j (1..tab_n) is centered at Y = y_t_root + j·(y_t_end−y_t_root)/(tab_n+1) (male: mirrored). N=4: 7.3, 9.6, 11.9, 14.2.
- Each tab: full slit width in X, tab_t in Y, Z 0 to tab_h.

## How to run

```python
import sys
p = r"<pasta-do-repositorio>\cad\scripts"
if p not in sys.path: sys.path.insert(0, p)
for m in [m for m in sys.modules if m.split(".")[0] == "dupont"]: del sys.modules[m]
from dupont import run
run.main(stage=K, n=4)      # runs checks 1..K, saves cad/dupont_4v_{female,male}.FCStd
```

For a RED run, use `save=False, suffix="_tmp"`. Give `execute_code` `timeout=600` (`polarized` does about 860 boolean operations). Reuse helpers from `lib.py` (`poly_sketch`, `pad`, `pocket`, `rect`, `val`, `inside`, `shape`). V1 source is at tag `v1`.

---

### Task 0: Git (orchestrator, no subagent)

- [ ] `git checkout main && git merge --no-ff fix/nervuras-suporte`; `git tag v1`; `git checkout -b feat/conectores-v2`.
- [ ] Save this plan to `docs/superpowers/plans/2026-12-07-conectores-v2.md`; write the Portuguese design doc `docs/superpowers/specs/2026-12-07-conectores-v2-design.md` from "Resumo" and "Geometry".
- [ ] Commit both with `docs/sketches/proposta_*.png`. Expected: `git status` shows only `printable/` and `cad/view_t.FCStd`.

### Task 1: Parameters and critical-view sketches (stage 1)

**Files:** Modify `params.py`, `female.py`, `male.py`, `checks.py`, `run.py`. Delete `coupon.py`, `cad/coupon*.FCStd`, `stl/coupon*.stl`, `stl/dupont_4v_male.stl`.

**Interfaces — Produces:** the parameters above; sketches `S1_F_plan` (XY), `S1_F_front` (XZ), `S1_F_tongue` (YZ), `S1_M_plan` (XY), `S1_M_front` (XZ), `S1_M_tongue` (YZ); `run.main` without coupon functions.

- [ ] Write `checks.stage1(f, m)`: each sketch solves and is fully constrained; `width_x(f,"S1_F_plan") ≈ 19.36` (computed from Params); `ymax(f,"S1_F_plan") ≈ body_len+relief_len_f`; `width_x(m,"S1_M_front") ≈ x_out_pos−x_out_neg`; `zmax(m,"S1_M_front") ≈ z_out_top`.
- [ ] Run stage 1. Expected: FAIL (sketch missing).
- [ ] Add the parameters and sketches. Remove V1 checks and builders that do not apply.
- [ ] Run stage 1. Expected: PASS. Commit.
- [ ] STOP. Show plan view, front view and tongue section of each part.

### Task 2: Blocking (stage 2)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

- [ ] Write `checks.stage2`: one valid solid each; female bbox X −W_body/2 to x_blade_out+pad_out, Y 0 to 23.6, Z 0 to H_body+key_h; male bbox X x_out_neg to x_out_pos, Y −21 to sock_depth, Z z_out_bot to z_out_top; the male at Y −10 has XMin = x_out_neg.
- [ ] Run. Expected: FAIL.
- [ ] Add solid volumes: body, relief, root block, blade, pad outline, guard, key step; male rear, bulkhead, socket.
- [ ] Run. Expected: PASS. Commit. STOP. Show isometric and mated views.

### Task 3: Cavities, socket and polarization (stage 3)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

**Interfaces — Produces:** `checks.polarized(f, m)`; `checks.floating_lines(s, support=()) -> list of (x, z, y_start, y_end)`.

`floating_lines` finds corners that start in mid-air in the print attitude, from the unrotated shape. Sample every edge parallel to Y each 0.1 mm (e = 0.02). A point p is a start point when `p+(e,0,e)` is material, and `p+(−e,0,e)` and `p+(e,0,−e)` are empty. Ignore points on the bed (x+z equals the minimum of the shape) and points inside a `support` box. Merge samples with the same (x, z); return the runs longer than 3.0 mm. Support boxes: latch slot (X > W_body/2, female, Y 0 to guard_y0+guard_t) and +X relief walls (X > 0, |Y| > body_len).

- [ ] Write `floating_lines`. At stages 3 and 4, print its result (tongue lines are expected until Task 5). Test it on the stage-3 male: it must report nothing on the rear-body −X edge or under the +X wall.
- [ ] Write `checks.stage3`: the V1 cavity, lip and pin-length assertions (`housings` helper from tag v1); mated `common < 1e-6`; correct female translated +Y by 0..14 in steps of 1 does not interfere (blade removed); and `polarized`:

```python
def polarized(f, m):
    q = lambda a: val(f, a)
    rigid = shape(f).cut(_box(q("W_body")/2 + 0.001, 20, q("root_len"), 30, -2, 8))  # no flexible blade
    flip = rigid.copy(); flip.rotate(V(0, 0, q("H_body")/2), V(0, 1, 0), 180)
    sock = shape(m).common(_box(-20, 20, 0, q("sock_depth"), -5, 12))
    for i in range(-20, 21):            # sideways shift, 0.25 steps
        for j in range(-10, 11):        # height shift, 0.1 steps
            p = flip.copy(); p.translate(V(i*0.25, q("sock_depth") - 3.0, j*0.1))
            v = p.common(sock).Volume
            assert v > 0.5, ("flipped plug enters", i*0.25, j*0.1, v)
```

- [ ] Run. Expected: FAIL (no socket cavity).
- [ ] Cut cavity, lip, relief gap, wall step, recess; stepped socket inner.
- [ ] Run. Expected: PASS. Commit. STOP. Show front section mated, and the flipped plug blocked at the mouth.

### Task 4: Latches (stage 4)

**Files:** Modify `female.py`, `male.py`, `checks.py`.

- [ ] Write `checks.stage4`:
  - slot box X W_body/2 to x_blade_in, Y root_len+root_fillet to blade_end, Z 0 to H_body is empty;
  - window box is empty;
  - female moved +Y 0.1: common 0; moved 0.5: common > 0.05;
  - hook overlap `x_blade_out+hook_h − x_sock_pos` is ≥ 0.5 and ≤ blade_gap − 0.4;
  - `1.5*blade_t*0.8/hook_dist**2 <= 0.02`;
  - pad front is behind the socket mouth (`pad_y0 > sock_depth`) and pad face is ≥ 1.5 outside x_out_pos;
  - V1 tongue assertions: `tongues_free`, `raked_catch`, seated housings, housings pulled 0.6 are held (without bed-chamfer branches).
- [ ] Run. Expected: FAIL.
- [ ] Add blade fillet, hook, ridges, window; call `tongue_features` for both parts.
- [ ] Run. Expected: PASS. Commit. STOP. Show XY section through the latch (mated) and a tongue section of each part.

### Task 5: Tabs, details and STL (stage 5)

**Files:** Modify `female.py`, `male.py`, `checks.py`, `run.py`.

**Interfaces — Produces:** `female.tabs(body, tag, sg)` shared by both parts; `checks.tab_boxes(d, sg)`; `run.export()` writes `stl/dupont_4v_female.stl` and `stl/dupont_4v_male.stl`.

- [ ] Write `checks.stage5`:
  - `floating_lines(shape, support) == []` for both parts (if it reports a line that this plan does not name, STOP and report it);
  - for each slit and each j: the tab box center is inside the part; the box midway between two tabs is empty;
  - stage 4 tongue checks run on `shape.cut(tab boxes)`, so tongues are free when the tabs are broken;
  - tie notches and pin-1 mark; whole bbox; mated common 0;
  - rebuild stage 4 with `clr_x` 0.15 and 0.35 (suffix `_chk`).
- [ ] Run. Expected: FAIL.
- [ ] Add tabs, tie notches, pin-1 mark.
- [ ] Run stage 5, then `run.export()`. Expected: PASS; two closed manifold meshes, in the model orientation (not rolled).
- [ ] Update the design doc with measured sizes and print notes (roll 45° with −X down and the floor toward the bed, brim, support threshold below 45°, support only in the latch slot and under the +X relief walls, break the tabs). Commit.
- [ ] STOP. Show both parts and a bottom view of the tabs. Do not merge into `main` without the user.

## Verification

- `run.main(stage=5, n=4)` passes all stage checks; `run.export()` passes.
- Close and open the saved `.FCStd` files: no invalid object.
- `git status`: clean except the two user files.
- Physical test (user): print both parts rolled 45°; break the tabs; test the latch and jumper pull-out.
