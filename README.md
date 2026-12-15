# JFET Self-Bias DC Lab (Lab 5)

โปรเจกต์เดี่ยว (ENG29 2121 Lab 05) สำหรับวิเคราะห์ N-channel JFET DC:
- Transfer Characteristic (Shockley): $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$
- Self-Bias Q-point: $V_{GS} = -I_D R_S$, $V_{DS}=V_{DD}-I_D(R_D+R_S)$
- ตรวจช่วงโมเดล (cutoff / invalid / saturation warning)

## Requirements
- Python 3.10+ (tested with Python 3.15.2)
- `matplotlib` (for plot)

Install dependency:
```bash
python -m pip install matplotlib
```

## Project structure
```text
jfet-analyzer/
├── README.md
├── src/
│   ├── jfet_model.py    # Shockley transfer model + validation
│   ├── self_bias.py     # self-bias solver + physical root + region check
│   └── main.py          # demo runner (prints results + saves plot)
├── docs/
│   ├── ideas.md
│   ├── design.md
│   └── validation.md
└── outputs/
    └── transfer_curve.png
```

## Run
```bash
python src/main.py
```

Interactive mode (กรอกค่าทีละช่องใน terminal):
```bash
python src/main.py --interactive
```

## Example (default demo case)
Inputs:
- `IDSS=8 mA`, `VP=-4 V`
- `VDD=15 V`, `RD=2 kOhm`, `RS=1 kOhm`

Observed output (summary):
- Transfer: `VGS=0V -> ID=8.0000 mA`, `VGS=-2V -> ID=2.0000 mA`, `VGS=-4V -> CUTOFF`
- Q-point (J4): `IDQ=2.0000 mA`, `VGSQ=-2.0000 V`, `VS=2.0000 V`, `VD=11.0000 V`, `VDS=9.0000 V`, `VALID_SATURATION`
- Warning case (J5, `VDD=6V`): `VDS=0V < limit 2V` -> `MODEL_NOT_APPLICABLE` warning
- Plot saved to `outputs/transfer_curve.png`

## Notes / model limits
- N-channel only, uses `VP = VGS(off) < 0`.
- Valid Shockley range: `VP <= VGS <= 0`; `VGS <= VP` is treated as cutoff (`ID≈0`); `VGS > 0` is rejected.
- Self-bias assumes `IG≈0`, `VG≈0` (RG not used in DC Q-point equation).
- Saturation check: `VDS >= VGS - VP`. If not satisfied, program warns and does not claim a trusted saturation Q-point.

## Evidence
- Design: `docs/design.md`
- Validation cases + manual calculations: `docs/validation.md`
- Plot: `outputs/transfer_curve.png`
