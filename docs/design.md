# JFET Analyzer — Design

## Problem Statement
นักศึกษาและผู้เรียนวงจรอิเล็กทรอนิกส์ต้องการเครื่องมือสำหรับคำนวณและตรวจสอบ DC operating point ของวงจร N-channel JFET Self-Bias โดยไม่ต้องแก้สมการกำลังสองด้วยมือทุกครั้ง โปรแกรมนี้รับพารามิเตอร์วงจร แล้วคำนวณ Transfer Characteristic ($I_D$ vs $V_{GS}$) และ Q-point จากการตัดกันของ Shockley equation กับ self-bias line พร้อมตรวจสอบช่วงการทำงานของโมเดลเพื่อช่วยให้ตีความผลได้ถูกต้อง

## Functional Requirements
- FR-01 (Transfer model): โปรแกรมรับ `IDSS` (mA), `VP` (V, ต้อง < 0) และสร้างข้อมูล Transfer Curve ในช่วง `VP <= VGS <= 0` โดยใช้ $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$; กรณี `VGS <= VP` ให้ผล $I_D \approx 0$ (cutoff) และกรณี input นอกโมเดลให้แจ้ง error/warning
- FR-02 (Self-bias solver): โปรแกรมรับ `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V) แล้วคำนวณ $I_{DQ}, V_{GSQ}, V_S, V_D, V_{DS}$ โดยใช้ $V_G\approx 0, I_G\approx 0, V_{GS}=-I_D R_S$ และเลือกเฉพาะรากที่อยู่ในช่วงฟิสิกส์ `VP <= VGS <= 0`
- FR-03 (Output + plot + warning): โปรแกรมแสดงผลลัพธ์พร้อมหน่วย (mA, V, kΩ) และแสดงกราฟ `ID (mA) vs VGS (V)` พร้อมจุด Q-point; ถ้าไม่ผ่านเงื่อนไข saturation ($V_{DS} < V_{GS}-V_P$) หรือค่านอกช่วงโมเดล ให้แสดง Warning/Model not applicable โดยไม่รายงานว่าเป็น Q-point ที่เชื่อถือได้

## Non-functional Requirements
- NFR-01 (Units/consistency): ใช้หน่วย input เป็น mA, kΩ, V ทั้งระบบ และคำนวณแบบสอดคล้องกัน (ใช้ความจริงว่า mA*kΩ = V) โดยแสดงหน่วยในทุกค่าที่พิมพ์/พล็อต
- NFR-02 (Reproducibility/validation): รันได้ด้วยคำสั่ง Python ที่ระบุใน README บนเครื่องที่มี Python + matplotlib; มีข้อความ error ชัดเจนเมื่อ input ผิด และมีกรณีทดสอบบันทึกใน `docs/validation.md`

## Input / Output Contract
| Name | Type | Unit | Range/Constraint | Notes |
|---|---|---:|---|---|
| IDSS | float | mA | > 0 | JFET drain saturation current |
| VP | float | V | < 0 | N-channel pinch-off, ใช้สัญลักษณ์ $V_P=V_{GS(off)}<0$ |
| VGS (for transfer sampling) | float/list | V | VP <= VGS <= 0 for Shockley curve | นอกช่วง: <=VP คือ cutoff, >0 คือ invalid |
| VDD | float | V | > 0 | Supply voltage |
| RD | float | kOhm | > 0 | Drain resistor |
| RS | float | kOhm | > 0 | Source resistor (self-bias) |

### Assumptions
- N-channel JFET self-bias เท่านั้น
- $I_G \approx 0$, gate grounded through RG ดังนั้น $V_G \approx 0$ ($R_G$ ไม่ถูกใช้ในสมการ DC Q-point)
- DC Shockley model ในช่วงที่เหมาะสมเท่านั้น

### Outputs
- Transfer table/samples: `VGS (V)`, `ID (mA)`
- Q-point: `IDQ (mA)`, `VGSQ (V)`, `VS (V)`, `VD (V)`, `VDS (V)`
- Status: `VALID_SATURATION` / `CUTOFF` / `INVALID_INPUT` / `MODEL_NOT_APPLICABLE` พร้อมข้อความอธิบาย
- Plot: `outputs/transfer_curve.png` (กราฟ ID-VGS และเครื่องหมาย Q-point เมื่อคำนวณได้)

## Acceptance Criteria
- AC-01 (J1): `IDSS=8 mA, VP=-4 V, VGS=0 V` -> `ID = 8.0 mA`
- AC-02 (J3): `IDSS=8 mA, VP=-4 V, VGS=-2 V` -> `ID = 2.0 mA` (จาก Shockley)
- AC-03 (J4): `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` -> ได้ Q-point ที่อยู่ในช่วง `VP<=VGS<=0` และตรวจสอบ $V_{DS} >= V_{GS}-V_P$ ผ่าน (saturation)
- AC-04 (J5): เปลี่ยนจาก J4 เป็น `VDD=6 V` (ค่าอื่นเท่าเดิม) -> โปรแกรมต้องตรวจเงื่อนไขโมเดลและแสดง Warning/Model not applicable เมื่อไม่อยู่ใน saturation ที่เชื่อถือได้ (ไม่แสดงเป็นผลสำเร็จปกติ)

## Out-of-Scope
- ~~Flask web app / GUI / live knobs~~ (superseded — see Addendum below; Flask form was later approved by Achisak)
- Bias แบบอื่น (voltage divider, fixed bias ฯลฯ), MOSFET, AC small-signal
- SPICE/ngspice integration
- ~~Automated unit test framework (จะใช้ validation cases แบบ manual+program output)~~ (superseded — see Addendum; `tests/test_web.py` ถูกเพิ่มภายหลัง)

## Architecture / Data Flow

```mermaid
flowchart LR
    A[User inputs / constants\nIDSS,VP,VDD,RD,RS] --> B[Validate inputs & units\nVP<0, IDSS>0, R>0, VDD>0]
    B -->|invalid| E[Error / Warning message]
    B -->|valid| C[Transfer Model\nShockley ID(VGS)\nVP..0 samples]
    B -->|valid| D[Self-Bias Solver\nsolve VGS=-ID*RS\nchoose physical root]
    C --> F[Plot ID-VGS + Q-point]
    D --> G[Region check\nVDS >= VGS-VP ?]
    G --> H[Result table + status]
    F --> H
    H --> I[Student verification\nmanual calc vs observed]
```

### Module responsibilities
- `src/jfet_model.py`: ฟังก์ชันคำนวณ Shockley, clamp/cutoff rule, สร้างจุด transfer curve (ไม่ยุ่งกับ CLI/plot)
- `src/self_bias.py`: ฟังก์ชันแก้ Q-point self-bias, เลือกรากที่ valid, คำนวณ $V_S,V_D,V_{DS}$ และตรวจ saturation region
- `src/main.py` (หรือ `run_lab5.py`): รับค่าเคสตัวอย่าง/พารามิเตอร์, เรียกโมเดล, พิมพ์ตารางผล, วาดกราฟลง `outputs/transfer_curve.png`
- `docs/validation.md`: บันทึก Expected/Observed/PASS-FAIL

## Design Decision
- Design reviewed and approved by me: Achisak (อนุมัติแบบออกแบบก่อนเขียนโค้ด)
- Reason: เลือก CLI/script + matplotlib เพราะตรงข้อกำหนด Lab 5 (Transfer + Self-bias + กราฟ + รันจริง) และทำเสร็จใน 3 ชม. ได้ โดยยังคงตรวจหน่วย/ช่วงโมเดล/physical root ตามหลักวิศวกรรม และหลีกเลี่ยง Flask ที่เกิน scope

## Addendum — Flask Web Form (approved later by Achisak)
Achisak ขอเพิ่ม “เว็บแอปจริง ๆ” แบบฟอร์มกรอกค่า หลังจากเห็นผล CLI แล้ว (ยืนยันเมื่อ 2026-12-15) จึงปรับขอบเขตโดยยังใช้โมดูลวิศวกรรมเดิมไม่ซ้ำโค้ด

- FR-04 (Web form): `webapp.py` ให้บริการ `GET /` แสดงฟอร์มรับ `IDSS, VP, VDD, RD, RS` พร้อมหน่วย และ `POST /` ส่งค่าไป `self_bias.solve_self_bias` แล้ว render ผลเป็นตาราง
- NFR-03 (HTTP behaviour): ข้อมูลผิดพลาดต้องตอบ HTTP 200 พร้อมข้อความที่ระบุชื่อ field (เช่น `VP`) และต้องไม่แสดงผลสำเร็จปลอม
- AC-05: `POST /` ด้วยค่าอ้างอิง J4 ต้องแสดง `2.0000 mA`, `-2.0000 V`, `9.0000 V`, `VALID_SATURATION`
- AC-06: `POST /` ด้วย `VP=4` หรือ `VDD=6` ต้องแสดง error/warning ที่ชื่อ field/status โดยไม่รายงาน `VALID_SATURATION`
- FR-05 (Web plot): `GET /plot?idss=...&vp=...&rs=...&vgsq=...&idq=...` ต้องคืน PNG ของกราฟ Transfer ที่มี label แกน (`VGS (V)`, `ID (mA)`), เส้น self-bias `ID=-VGS/RS` (เส้นประ) และเครื่องหมาย Q-point ที่จุดตัดของสองเส้น
- AC-07: ผลลัพธ์จาก `POST /` ต้องแสดง `<img src="/plot?...&rs=...">` และ `GET /plot` ต้องคืน `image/png` (ตรวจด้วย Flask test client)
- AC-08: เส้น self-bias ต้องผ่าน `(VGS=-2 V, ID=2 mA)` เมื่อ `RS=1 kΩ` (ตรวจ `self_bias.self_bias_id`) และ `/plot?rs=0` ต้องตอบ 400 พร้อมข้อความ `RS`
- Architecture เพิ่มเติม: Browser → `webapp.py` (HTTP/parse) → `src/self_bias.py` → `templates/index.html` → `src/jfet_model.py`/matplotlib (plot route)
- ยังคงใช้ `src/jfet_model.py` และ `src/main.py` สำหรับ Transfer/validation เดิมตาม Lab 5
- Design reviewed and approved by me (addendum): Achisak — ต้องการฟอร์มกรอกค่าใช้งานจริงบน browser
