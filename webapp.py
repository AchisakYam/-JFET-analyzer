"""Minimal Flask web app for the N-channel JFET self-bias Lab 5 project.

HTTP only: read the form, call the existing engineering functions, render the
template. Units are supplied by the form contract: mA, kOhm and V.
"""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path

from flask import Flask, Response, render_template, request

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from jfet_model import transfer_curve, validate_jfet_params  # noqa: E402
from self_bias import self_bias_id, solve_self_bias  # noqa: E402

FIELDS = (
    ("idss", "IDSS", "mA"),
    ("vp", "VP", "V"),
    ("vdd", "VDD", "V"),
    ("rd", "RD", "kΩ"),
    ("rs", "RS", "kΩ"),
)


class FormError(ValueError):
    """A validation error that can be shown safely in the form."""


def _read_number(form, key: str, label: str) -> float:
    raw = (form.get(key) or "").strip()
    try:
        return float(raw)
    except ValueError:
        raise FormError(f"{label}: please enter a valid number (unit shown in the form).")


def _read_optional_number(form, key: str, label: str, default: float) -> float:
    raw = (form.get(key) or "").strip()
    if raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        raise FormError(f"{label}: please enter a valid number (unit shown in the form).")


def _sample_transfer_points(points, count: int = 5):
    if len(points) <= count:
        return points
    indices = [round(i * (len(points) - 1) / (count - 1)) for i in range(count)]
    return [points[idx] for idx in indices]


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/", methods=["GET", "POST"])
    def index():
        values = {key: (request.form.get(key) or "") for key, _, _ in FIELDS}
        values["vgs_min"] = (request.form.get("vgs_min") or "").strip()
        values["vgs_max"] = (request.form.get("vgs_max") or "").strip()
        error = None
        result = None
        transfer_samples = None
        plot_vgs_min = None
        plot_vgs_max = None

        if request.method == "POST":
            try:
                params = {
                    key: _read_number(request.form, key, label)
                    for key, label, _ in FIELDS
                }
                vgs_min_v = _read_optional_number(
                    request.form, "vgs_min", "VGS min", params["vp"]
                )
                vgs_max_v = _read_optional_number(
                    request.form, "vgs_max", "VGS max", 0.0
                )
                curve_points = transfer_curve(
                    params["idss"],
                    params["vp"],
                    vgs_min_v=vgs_min_v,
                    vgs_max_v=vgs_max_v,
                    steps=200,
                )
                result = solve_self_bias(
                    vdd_v=params["vdd"],
                    rd_kohm=params["rd"],
                    rs_kohm=params["rs"],
                    idss_ma=params["idss"],
                    vp_v=params["vp"],
                )
                transfer_samples = _sample_transfer_points(curve_points, count=5)
                plot_vgs_min = vgs_min_v
                plot_vgs_max = vgs_max_v
            except (FormError, ValueError) as exc:
                error = str(exc)
                result = None
                transfer_samples = None

        return render_template(
            "index.html",
            fields=FIELDS,
            values=values,
            error=error,
            result=result,
            transfer_samples=transfer_samples,
            plot_vgs_min=plot_vgs_min,
            plot_vgs_max=plot_vgs_max,
        )

    @app.route("/plot")
    def plot():
        """Render Shockley curve + self-bias line and mark their intersection."""
        try:
            idss_ma = float(request.args.get("idss", "8"))
            vp_v = float(request.args.get("vp", "-4"))
            rs_kohm = float(request.args.get("rs", "1"))
            vgsq_v = float(request.args.get("vgsq", "0"))
            idq_ma = float(request.args.get("idq", "0"))
            raw_vgs_min = (request.args.get("vgs_min") or "").strip()
            raw_vgs_max = (request.args.get("vgs_max") or "").strip()
            vgs_min_v = vp_v if raw_vgs_min == "" else float(raw_vgs_min)
            vgs_max_v = 0.0 if raw_vgs_max == "" else float(raw_vgs_max)

            validate_jfet_params(idss_ma, vp_v)
            self_bias_id(0.0, rs_kohm)  # validate RS with the engineering rule
            points = transfer_curve(
                idss_ma,
                vp_v,
                vgs_min_v=vgs_min_v,
                vgs_max_v=vgs_max_v,
                steps=200,
            )
        except ValueError as exc:
            return Response(str(exc), status=400, mimetype="text/plain")

        import matplotlib

        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt

        line_vgs = [vgs_min_v + (vgs_max_v - vgs_min_v) * i / 80 for i in range(81)]
        line_id = [self_bias_id(vgs, rs_kohm) for vgs in line_vgs]

        fig, ax = plt.subplots(figsize=(6.4, 4.2))
        ax.plot(
            [point.vgs_v for point in points],
            [point.id_ma for point in points],
            color="#07766e",
            linewidth=2,
            label=r"Shockley: $I_D=I_{DSS}(1-V_{GS}/V_P)^2$",
        )
        ax.plot(
            line_vgs,
            line_id,
            color="#6a4c93",
            linestyle="--",
            linewidth=2,
            label=r"Self-bias: $I_D=-V_{{GS}}/R_S$ ($R_S={:.2f}$ kΩ)".format(rs_kohm),
        )
        if math.isfinite(vgsq_v) and math.isfinite(idq_ma):
            ax.scatter(
                [vgsq_v],
                [idq_ma],
                color="#a65a2c",
                zorder=5,
                label=r"Q-point ($V_{GSQ}$, $I_{DQ}$)",
            )
        ax.set_xlabel(r"$V_{GS}$ (V)")
        ax.set_ylabel(r"$I_D$ (mA)")
        ax.set_title(
            r"N-channel JFET: $V_P={:.2f}$ V, $R_S={:.2f}$ kΩ".format(vp_v, rs_kohm)
        )
        y_top = max(
            max(point.id_ma for point in points),
            max(line_id),
            idq_ma if math.isfinite(idq_ma) else 0.0,
            1.0,
        )
        ax.set_ylim(bottom=0, top=y_top * 1.05)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best")
        fig.tight_layout()

        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=120)
        plt.close(fig)
        buffer.seek(0)
        return Response(buffer.getvalue(), mimetype="image/png")

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
