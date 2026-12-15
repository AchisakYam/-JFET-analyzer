"""Run Lab 5 JFET transfer + self-bias demo.

Usage examples:
  python src/main.py
  python src/main.py --interactive
  python src/main.py --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
  python src/main.py --vdd 6   (warning case)

Outputs:
- Prints transfer check points and self-bias Q-point results
- Saves transfer curve plot to outputs/transfer_curve.png
"""

from __future__ import annotations

from pathlib import Path
import argparse
import math
import sys

# Allow running as: python src/main.py
THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from jfet_model import shockley_id, transfer_curve, validate_jfet_params
from self_bias import solve_self_bias


def fmt(v: float, digits: int = 4) -> str:
    if math.isnan(v):
        return "nan"
    return f"{v:.{digits}f}"


def print_transfer_case(idss_ma: float, vp_v: float, vgs_v: float) -> None:
    p = shockley_id(idss_ma, vp_v, vgs_v)
    print(f"  VGS={vgs_v:>7.2f} V -> ID={fmt(p.id_ma):>8} mA [{p.status}]")


def run_transfer_demo(idss_ma: float, vp_v: float) -> list:
    print("=== Transfer Characteristic (Shockley) ===")
    print(f"Inputs: IDSS={idss_ma} mA, VP={vp_v} V (N-channel, valid range: VP < VGS <= 0)")
    for vgs in [0.0, -1.0, -2.0, -3.0, vp_v]:
        try:
            print_transfer_case(idss_ma, vp_v, vgs)
        except ValueError as e:
            print(f"  VGS={vgs:>7.2f} V -> ERROR: {e}")
    points = transfer_curve(idss_ma, vp_v, steps=200)
    print(f"Generated {len(points)} curve points from VGS={vp_v} V to 0 V")
    return points


def print_self_bias_case(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v):
    print("\n=== Self-Bias Q-Point ===")
    print(
        "Inputs: "
        f"VDD={vdd_v} V, RD={rd_kohm} kOhm, RS={rs_kohm} kOhm, IDSS={idss_ma} mA, VP={vp_v} V"
    )
    print("Assumptions: N-channel JFET self-bias, IG~0, VG~0, VGS=-ID*RS")
    r = solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    print(f"  IDQ  = {fmt(r.idq_ma)} mA")
    print(f"  VGSQ = {fmt(r.vgsq_v)} V")
    print(f"  VS   = {fmt(r.vs_v)} V")
    print(f"  VD   = {fmt(r.vd_v)} V")
    print(f"  VDS  = {fmt(r.vds_v)} V")
    print(f"  Status: {r.status}")
    print(f"  Note: {r.message}")
    return r


def save_plot(points, q_point, out_path: Path, title_extra: str = "") -> None:
    import matplotlib.pyplot as plt

    xs = [p.vgs_v for p in points]
    ys = [p.id_ma for p in points]

    plt.figure(figsize=(7.5, 4.8))
    plt.plot(xs, ys, label="Shockley transfer curve", color="#07766e", linewidth=2)
    plt.axhline(0, color="#888888", linewidth=0.8)
    plt.axvline(0, color="#888888", linewidth=0.8)

    plt.scatter([0], [points[-1].id_ma], color="#103658", zorder=3, label=f"IDSS={points[-1].id_ma:.2f} mA @ VGS=0V")
    plt.scatter([xs[0]], [0], color="#a65a2c", zorder=3, label=f"VP={xs[0]:.2f} V (cutoff)")

    if q_point and q_point.status == "VALID_SATURATION" and not math.isnan(q_point.vgsq_v):
        plt.scatter([q_point.vgsq_v], [q_point.idq_ma], color="#d62728", s=60, zorder=4,
                    label=f"Q-point ({q_point.vgsq_v:.2f} V, {q_point.idq_ma:.2f} mA)")
        plt.annotate("Q", (q_point.vgsq_v, q_point.idq_ma), textcoords="offset points", xytext=(6, 6))

    title = "N-channel JFET Transfer Characteristic (Shockley)"
    if title_extra:
        title += f"\n{title_extra}"
    plt.title(title)
    plt.xlabel("VGS (V)")
    plt.ylabel("ID (mA)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"\nSaved plot: {out_path}")


def ask_float(label: str, default: float) -> float:
    while True:
        raw = input(f"{label} [{default}]: ").strip()
        if raw == "":
            return default
        try:
            return float(raw)
        except ValueError:
            print("  กรุณาใส่ตัวเลขให้ถูกต้อง / Please enter a valid number.")


def run_interactive() -> argparse.Namespace:
    print("=== JFET Self-Bias DC Lab (Interactive) ===")
    print("กด Enter เพื่อใช้ค่า default ของแต่ละช่อง")
    print("Units: IDSS=mA, VP=V (negative), VDD=V, RD=kOhm, RS=kOhm\n")
    args = argparse.Namespace(
        idss=ask_float("IDSS (mA)", 8.0),
        vp=ask_float("VP (V, negative)", -4.0),
        vdd=ask_float("VDD (V)", 15.0),
        rd=ask_float("RD (kOhm)", 2.0),
        rs=ask_float("RS (kOhm)", 1.0),
        also_warning_case=False,
        no_plot=False,
        interactive=True,
    )
    return args


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="JFET self-bias DC lab (N-channel)")
    p.add_argument("--idss", type=float, default=8.0, help="IDSS in mA (default: 8)")
    p.add_argument("--vp", type=float, default=-4.0, help="VP=VGS(off) in V, negative (default: -4)")
    p.add_argument("--vdd", type=float, default=15.0, help="VDD in V (default: 15)")
    p.add_argument("--rd", type=float, default=2.0, help="RD in kOhm (default: 2)")
    p.add_argument("--rs", type=float, default=1.0, help="RS in kOhm (default: 1)")
    p.add_argument("--interactive", "-i", action="store_true", help="Prompt for inputs in terminal")
    p.add_argument("--also-warning-case", action="store_true", help="Also run VDD=6V warning case")
    p.add_argument("--no-plot", action="store_true", help="Skip saving plot")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.interactive:
        args = run_interactive()

    idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm = args.idss, args.vp, args.vdd, args.rd, args.rs

    validate_jfet_params(idss_ma, vp_v)
    points = run_transfer_demo(idss_ma, vp_v)
    q = print_self_bias_case(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)

    # Show warning case for lab evidence (J5) by default for the reference case
    if args.also_warning_case or (not args.interactive and vdd_v == 15.0 and idss_ma == 8.0 and vp_v == -4.0):
        print_self_bias_case(vdd_v=6.0, rd_kohm=rd_kohm, rs_kohm=rs_kohm, idss_ma=idss_ma, vp_v=vp_v)

    out_path = THIS_DIR.parent / "outputs" / "transfer_curve.png"
    if not args.no_plot:
        try:
            save_plot(points, q, out_path, title_extra=f"IDSS={idss_ma} mA, VP={vp_v} V, VDD={vdd_v} V")
        except ModuleNotFoundError as e:
            print(f"\nPlot skipped: {e}. Install matplotlib to generate {out_path}.")


if __name__ == "__main__":
    main()
