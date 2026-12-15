# Validation

Test environment: Python 3.15.2, matplotlib 3.11.2, command `python src/main.py`

| Case | Input | Expected (manual/reference) | Observed (program) | PASS/FAIL | Notes |
|---|---|---|---|---|---|
| J1 (Transfer) | IDSS=8 mA, VP=-4 V, VGS=0 V | ID = IDSS = 8 mA | ID=8.0000 mA [VALID] | PASS | At VGS=0, Shockley gives max drain current |
| J2 (Transfer cutoff) | IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP) | ID ≈ 0 mA (cutoff) | ID=0.0000 mA [CUTOFF] | PASS | At pinch-off boundary |
| J3 (Transfer) | IDSS=8 mA, VP=-4 V, VGS=-2 V | ID = 8*(1-(-2/-4))^2 = 2 mA | ID=2.0000 mA [VALID] | PASS | Manual Shockley substitution |
| J4 (Self-bias normal) | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V | Physical root in VP<=VGS<=0; saturation satisfied | IDQ=2.0000 mA, VGSQ=-2.0000 V, VS=2.0000 V, VD=11.0000 V, VDS=9.0000 V, Status=VALID_SATURATION | PASS | Matches quadratic physical root; VDS >= VGS-VP |
| J5 (Low VDD warning) | VDD=6 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V | Model/saturation must be checked; should warn if not satisfied | IDQ=2.0000 mA, VGSQ=-2.0000 V, VDS=0.0000 V, Status=MODEL_NOT_APPLICABLE, Warning shown | PASS | Correctly warns (VDS 0 < limit 2 V), not reported as trusted Q-point |
| J6 (Invalid input) | VP=+4 V (invalid for N-channel) or VGS>0 | Reject invalid/model-limit input with clear error | CLI & tests raise ValueError: `VP must be < 0 V...` / `VGS max must be <= 0 V...` | PASS | Verified via CLI (`--vp 4`, `--vgs-max 1`) and `tests/test_jfet_model.py` |

## Manual calculations

### Transfer (J1/J3)
Shockley equation (N-channel, VP < 0): $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$, valid for $V_P <= V_{GS} <= 0$.

- J1: $V_{GS}=0$ V
  $I_D = 8\,(1 - 0/(-4))^2 = 8\,(1-0)^2 = 8\,\text{mA}$ ✔ matches program (8.0000 mA)

- J3: $V_{GS}=-2$ V
  $I_D = 8\,(1 - (-2)/(-4))^2 = 8\,(1 - 0.5)^2 = 8\,(0.25)=2\,\text{mA}$ ✔ matches program (2.0000 mA)

### Self-bias (J4/J5)
Self-bias equations: $V_G\approx 0$, $V_{GS}=-I_D R_S$, $V_D=V_{DD}-I_D R_D$, $V_{DS}=V_{DD}-I_D(R_D+R_S)$.
Substitute $V_{GS}=-I_D R_S$ into Shockley:

$8(1 - (-I_D*1)/(-4))^2 = 8(1 - I_D/4)^2 = I_D$

$8(1 - I_D/2 + I_D^2/16) = I_D$
$8 - 4I_D + 0.5 I_D^2 - I_D = 0$
$0.5 I_D^2 - 5I_D + 8 = 0$
Multiply by 2: $I_D^2 - 10I_D + 16 = 0$
$(I_D-2)(I_D-8)=0 => I_D=2\text{ mA or }8\text{ mA}$

Root selection (physical range $V_P <= V_{GS} <= 0$, i.e. -4 to 0 V):
- $I_D=8$ mA => $V_{GS}=-8*1=-8$ V (reject: below $V_P=-4$ V)
- $I_D=2$ mA => $V_{GS}=-2*1=-2$ V (valid)

J4 ($V_{DD}=15$ V):
$V_S=2*1=2$ V, $V_D=15-2*2=11$ V, $V_{DS}=11-2=9$ V.
Saturation check: $V_{DS} >= V_{GS}-V_P ? 9 >= (-2 - (-4)) => 9 >= 2$ ✔ VALID_SATURATION.

J5 ($V_{DD}=6$ V, same bias/root): $I_{DQ}=2$ mA, $V_{GSQ}=-2$ V still from same equation.
$V_S=2$ V, $V_D=6-2*2=2$ V, $V_{DS}=2-2=0$ V.
Saturation check: $0 >= 2$ ❌ not satisfied => MODEL_NOT_APPLICABLE warning (correct).

## Automated test verification (Transfer + Self-Bias + Flask)
Command: `python -m unittest discover -s tests -v` → 14 tests, all PASS.

| Case | Check | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| W1 | `GET /` | form fields with mA / kΩ / V units | all five fields present with units | PASS |
| W2 | `POST /` with J4 values | Q-point + units + `VALID_SATURATION` + plot URL containing `rs=1` | `2.0000 mA`, `-2.0000 V`, `9.0000 V`, `VALID_SATURATION`, `/plot?...&rs=1` | PASS |
| W3 | `POST /` with `VP=4` | field-named error, no false success | `VP` + `N-channel`, no `VALID_SATURATION` | PASS |
| W4 | `POST /` with `VDD=6` | warning instead of success | `MODEL_NOT_APPLICABLE` + `Warning` | PASS |
| W5 | `GET /plot?idss=8&vp=-4&rs=1&vgsq=-2&idq=2` | PNG with Shockley + self-bias line + Q-point | `200`, `image/png`, PNG signature | PASS |
| W6 | `GET /plot?...&rs=0` | reject invalid RS | `400`, message contains `RS` | PASS |
| W7 | `self_bias_id(-2, 1)` | self-bias line passes through J4 Q-point | `2.0 mA` | PASS |
| W8 | `POST /` & `GET /plot` with `vgs_min=-6, vgs_max=-1` | Transfer Curve sample table + PNG over custom VGS range | `Transfer Curve Samples (-6.00 V to -1.00 V)` and `200 image/png` | PASS |
| W9 | `POST /` with `vgs_max=0.5` | reject `VGS max > 0` without false success | error naming `VGS max`, no `VALID_SATURATION` | PASS |
| T1 | `test_jfet_model.py` (`transfer_curve` + `shockley_id`) | key points, custom VGS range with cutoff, invalid range/params rejected | 4/4 tests PASS | PASS |

Visual check in browser: the dashed self-bias line `ID = -VGS/RS` crosses the solid Shockley curve exactly at the orange Q-point marker for J4.
