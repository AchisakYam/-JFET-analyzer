"""JFET transfer characteristic model (N-channel, Shockley).

Units convention for this project:
- Current: mA
- Voltage: V
- Resistance: kOhm
(Consistent because mA * kOhm = V)
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TransferPoint:
    vgs_v: float
    id_ma: float
    status: str  # VALID | CUTOFF


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    if idss_ma <= 0:
        raise ValueError("IDSS must be > 0 mA")
    if vp_v >= 0:
        raise ValueError("VP must be < 0 V for an N-channel JFET (use VP = VGS(off) < 0)")


def shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> TransferPoint:
    """Return ID for a given VGS using Shockley equation with model-limit checks."""
    validate_jfet_params(idss_ma, vp_v)

    if vgs_v > 0:
        raise ValueError("VGS must be <= 0 V for this N-channel JFET lab model (gate forward bias not modeled)")
    if vgs_v <= vp_v:
        # Cutoff region: at/beyond pinch-off
        return TransferPoint(vgs_v=vgs_v, id_ma=0.0, status="CUTOFF")

    # Valid Shockley region: VP < VGS <= 0
    id_ma = idss_ma * (1.0 - (vgs_v / vp_v)) ** 2
    # Numerical guard
    if id_ma < 0:
        id_ma = 0.0
    if id_ma > idss_ma:
        id_ma = idss_ma
    return TransferPoint(vgs_v=vgs_v, id_ma=id_ma, status="VALID")


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_min_v: float | None = None,
    vgs_max_v: float = 0.0,
    steps: int = 200,
) -> list[TransferPoint]:
    """Generate transfer-curve samples across a VGS range (default: VP to 0 V)."""
    validate_jfet_params(idss_ma, vp_v)
    start_v = vp_v if vgs_min_v is None else float(vgs_min_v)
    end_v = float(vgs_max_v)

    if end_v > 0:
        raise ValueError("VGS max must be <= 0 V for this N-channel JFET lab model")
    if start_v >= end_v:
        raise ValueError("VGS min must be < VGS max")
    if steps < 2:
        raise ValueError("steps must be >= 2")

    points: list[TransferPoint] = []
    for i in range(steps + 1):
        vgs_v = start_v + (end_v - start_v) * (i / steps)
        points.append(shockley_id(idss_ma, vp_v, vgs_v))
    return points
