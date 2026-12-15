"""Self-bias DC analysis for N-channel JFET.

Circuit assumptions (Lab 5):
- N-channel JFET self-bias
- VG ~= 0 V (gate returned to ground through RG, IG ~= 0)
- VS = ID * RS
- VGS = VG - VS = -ID * RS
- VD = VDD - ID * RD
- VDS = VDD - ID * (RD + RS)

Units: mA, kOhm, V (mA*kOhm = V)
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from jfet_model import validate_jfet_params, shockley_id


@dataclass(frozen=True)
class SelfBiasResult:
    idq_ma: float
    vgsq_v: float
    vs_v: float
    vd_v: float
    vds_v: float
    status: str
    message: str


def _shockley_id_raw(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    return idss_ma * (1.0 - (vgs_v / vp_v)) ** 2


def self_bias_id(vgs_v: float, rs_kohm: float) -> float:
    """Return ID (mA) on the self-bias line ID = -VGS / RS.

    This is the straight line whose intersection with the Shockley transfer
    curve gives the DC operating point. Units: V / kOhm = mA.
    """
    if rs_kohm <= 0:
        raise ValueError("RS must be > 0 kOhm")
    return -vgs_v / rs_kohm


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> SelfBiasResult:
    validate_jfet_params(idss_ma, vp_v)
    if vdd_v <= 0:
        raise ValueError("VDD must be > 0 V")
    if rd_kohm <= 0 or rs_kohm <= 0:
        raise ValueError("RD and RS must be > 0 kOhm")

    # Solve ID = IDSS*(1 - VGS/VP)^2 with VGS = -ID*RS.
    # Quadratic: a*ID^2 + b*ID + c = 0 where
    # a = IDSS*(RS/VP)^2, b = 2*IDSS*RS/VP - 1, c = IDSS
    a = idss_ma * (rs_kohm / vp_v) ** 2
    b = 2.0 * idss_ma * (rs_kohm / vp_v) - 1.0
    c = idss_ma
    disc = b * b - 4.0 * a * c
    if disc < 0:
        return SelfBiasResult(
            idq_ma=float("nan"),
            vgsq_v=float("nan"),
            vs_v=float("nan"),
            vd_v=float("nan"),
            vds_v=float("nan"),
            status="NO_REAL_ROOT",
            message="No real mathematical root found for Shockley/self-bias equations.",
        )

    sqrt_disc = math.sqrt(disc)
    roots = [(-b + sqrt_disc) / (2.0 * a), (-b - sqrt_disc) / (2.0 * a)]

    # Select physically valid root: VP <= VGS <= 0 and ID >= 0
    valid = []
    for id_ma in roots:
        vgs_v = -id_ma * rs_kohm
        if 0.0 <= id_ma <= idss_ma + 1e-9 and (vp_v - 1e-9) <= vgs_v <= 1e-9:
            valid.append((id_ma, vgs_v))

    if not valid:
        details = ", ".join(
            f"ID={id_ma:.6g} mA, VGS={(-id_ma*rs_kohm):.6g} V" for id_ma in roots
        )
        return SelfBiasResult(
            idq_ma=float("nan"),
            vgsq_v=float("nan"),
            vs_v=float("nan"),
            vd_v=float("nan"),
            vds_v=float("nan"),
            status="NO_PHYSICAL_ROOT",
            message=(
                "No physical root in valid range VP <= VGS <= 0. "
                f"Quadratic roots: {details}. Check circuit parameters/model assumptions."
            ),
        )

    # If both appear valid (rare numeric edge), choose the one closer to Shockley curve.
    def score(item: tuple[float, float]) -> float:
        id_ma, vgs_v = item
        return abs(_shockley_id_raw(idss_ma, vp_v, vgs_v) - id_ma)

    idq_ma, vgsq_v = min(valid, key=score)
    # clamp tiny numeric drift
    if idq_ma < 0:
        idq_ma = 0.0
    if vgsq_v > 0:
        vgsq_v = 0.0
    if vgsq_v < vp_v:
        vgsq_v = vp_v

    vs_v = idq_ma * rs_kohm
    vd_v = vdd_v - idq_ma * rd_kohm
    vds_v = vd_v - vs_v  # same as VDD - ID*(RD+RS)

    # Saturation (pinch-off) condition for N-channel JFET: VDS >= VGS - VP
    saturation_limit_v = vgsq_v - vp_v
    if vds_v < saturation_limit_v:
        return SelfBiasResult(
            idq_ma=idq_ma,
            vgsq_v=vgsq_v,
            vs_v=vs_v,
            vd_v=vd_v,
            vds_v=vds_v,
            status="MODEL_NOT_APPLICABLE",
            message=(
                "Warning: VDS < VGS - VP (saturation condition not satisfied). "
                f"VDS={vds_v:.4g} V, limit={saturation_limit_v:.4g} V. "
                "Result is outside the valid Shockley saturation-region assumption."
            ),
        )

    if vds_v <= 0:
        return SelfBiasResult(
            idq_ma=idq_ma,
            vgsq_v=vgsq_v,
            vs_v=vs_v,
            vd_v=vd_v,
            vds_v=vds_v,
            status="MODEL_NOT_APPLICABLE",
            message="Warning: VDS <= 0 V; operating point is not physically valid for this circuit.",
        )

    return SelfBiasResult(
        idq_ma=idq_ma,
        vgsq_v=vgsq_v,
        vs_v=vs_v,
        vd_v=vd_v,
        vds_v=vds_v,
        status="VALID_SATURATION",
        message="Q-point is within model assumptions (Shockley + self-bias, saturation region).",
    )
