# JFET Self-Bias DC Lab (Lab 5)

โปรเจกต์เดี่ยว (ENG29 2121 Lab 05) สำหรับวิเคราะห์ N-channel JFET DC:
- Transfer Characteristic (Shockley): $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$
- Self-Bias Q-point: $V_{GS} = -I_D R_S$, $V_{DS}=V_{DD}-I_D(R_D+R_S)$
- ตรวจช่วงโมเดล (cutoff / invalid / saturation warning)
- มีทั้ง **Flask web form** และ **CLI + matplotlib**

## Requirements
- Python 3.10+ (tested with Python 3.15.2)
- `Flask` (web form)
- `matplotlib` (plot)

Install dependencies:
```bash
python -m pip install -r requirements.txt
```

## Project structure
```text
jfet-analyzer/
├── README.md
├── requirements.txt
├── webapp.py              # Flask HTTP layer: form -> self_bias -> template
├── templates/
│   └── index.html         # presentation only (units shown in labels)
├── src/
│   ├── jfet_model.py      # Shockley transfer model + validation
│   ├── self_bias.py       # self-bias solver + physical root + region check
│   └── main.py            # CLI demo runner (prints results + saves plot)
├── tests/
│   ├── test_jfet_model.py # transfer curve + VGS range checks
│   ├── test_self_bias.py  # self-bias line checks
│   └── test_web.py        # Flask test-client checks
├── docs/
│   ├── ideas.md
│   ├── design.md
│   └── validation.md
└── outputs/
    └── transfer_curve.png
```

## Run the web app
```bash
python webapp.py
```
แล้วเปิด `http://127.0.0.1:5000/` ใน browser

กรอกค่าตามหน่วยที่แสดงในฟอร์ม:
- `IDSS` (mA), `VP` (V)
- `VDD` (V), `RD` (kΩ), `RS` (kΩ)
- `VGS min` (V, optional — default `VP`), `VGS max` (V, optional — default `0`)

ตัวอย่างค่าที่ใช้งานได้ (J4):
- `IDSS=8`, `VP=-4`, `VDD=15`, `RD=2`, `RS=1`
- ผล: `IDQ=2.0000 mA`, `VGSQ=-2.0000 V`, `VS=2.0000 V`, `VD=11.0000 V`, `VDS=9.0000 V`, `VALID_SATURATION`
- หน้าเว็บแสดงกราฟ Transfer (เส้นทึบ Shockley), เส้น self-bias `ID = -VGS/RS` (เส้นประ) และจุด Q-point ที่จุดตัดของทั้งสองเส้น

ตัวอย่างที่ต้องแสดง warning (J5):
- เปลี่ยนเป็น `VDD=6` (ค่าอื่นเหมือนเดิม)
- ผล: `VDS=0.0000 V`, `MODEL_NOT_APPLICABLE` พร้อมข้อความเตือน ไม่รายงานผลสำเร็จ

ข้อความผิดพลาด เช่น `VP=4` จะแสดง `Input error` ที่ระบุ field `VP` และตอบ HTTP 200 (ไม่ขึ้น 500)

## Run the CLI (still available)
```bash
python src/main.py
```

Interactive mode (กรอกค่าทีละช่องใน terminal):
```bash
python src/main.py --interactive
```

Transfer Curve อย่างเดียวพร้อมกำหนดช่วง `VGS` เอง:
```bash
python src/main.py --transfer-only --idss 8 --vp -4 --vgs-min -5 --vgs-max 0
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Notes / model limits
- N-channel only, uses `VP = VGS(off) < 0`.
- Valid Shockley range: `VP <= VGS <= 0`; `VGS <= VP` is treated as cutoff (`ID≈0`); `VGS > 0` is rejected.
- Self-bias assumes `IG≈0`, `VG≈0` (RG not used in DC Q-point equation).
- Saturation check: `VDS >= VGS - VP`. If not satisfied, program warns and does not claim a trusted saturation Q-point.
- Web app keeps engineering math in `src/`; `webapp.py` and `templates/` only handle HTTP and presentation.

## Evidence
- Design: `docs/design.md`
- Validation cases + manual calculations: `docs/validation.md`
- Plot from CLI: `outputs/transfer_curve.png`
