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
from self_bias import solve_self_bias  # noqa: E402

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


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/", methods=["GET", "POST"])
    def index():
        values = {key: (request.form.get(key) or "") for key, _, _ in FIELDS}
        error = None
        result = None

        if request.method == "POST":
            try:
                params = {
                    key: _read_number(request.form, key, label)
                    for key, label, _ in FIELDS
                }
                result = solve_self_bias(
                    vdd_v=params["vdd"],
                    rd_kohm=params["rd"],
                    rs_kohm=params["rs"],
                    idss_ma=params["idss"],
                    vp_v=params["vp"],
                )
            except (FormError, ValueError) as exc:
                error = str(exc)
                result = None

        return render_template(
            "index.html",
            fields=FIELDS,
            values=values,
            error=error,
            result=result,
        )

    @app.route("/plot")
    def plot():
        """Render the transfer curve for the submitted IDSS/VP and mark the Q-point."""
        try:
            idss_ma = float(request.args.get("idss", "8"))
            vp_v = float(request.args.get("vp", "-4"))
            vgsq_v = float(request.args.get("vgsq", "0"))
            idq_ma = float(request.args.get("idq", "0"))
            validate_jfet_params(idss_ma, vp_v)
        except ValueError as exc:
            return Response(str(exc), status=400, mimetype="text/plain")

        import matplotlib

        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt

        points = transfer_curve(idss_ma, vp_v)
        fig, ax = plt.subplots(figsize=(6.4, 4.2))
        ax.plot(
            [point.vgs_v for point in points],
            [point.id_ma for point in points],
            color="#07766e",
            linewidth=2,
            label=r"Shockley: $I_D=I_{DSS}(1-V_{GS}/V_P)^2$",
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
        ax.set_title(r"N-channel JFET transfer characteristic ($V_P={:.2f}$ V)".format(vp_v))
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
