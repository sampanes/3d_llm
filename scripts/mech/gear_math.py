"""Validated gear-train geometry and kinematics in millimetres/radians.

The formulas are promoted from the MIT-licensed ``gear3d`` reference material
copied from the gear3d repo on 2026-10-14 (same author).  This module keeps the
load-bearing math independent of Blender, OpenSCAD, CadQuery, and rendering.

Angles accepted as gear pressure angles are degrees; motion angles are radians.
Ratio functions return ``driven speed / driver speed``.  External meshes reverse
direction (negative), while internal meshes preserve it (positive).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

TAU = 2.0 * math.pi


def _finite(value: float, name: str) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def _module(value: float) -> float:
    value = _finite(value, "module_mm")
    if value <= 0.0:
        raise ValueError("module_mm must be greater than zero")
    return value


def _teeth(value: int, name: str = "teeth") -> int:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be an integer >= 3")
    numeric = _finite(value, name)
    if not numeric.is_integer() or numeric < 3:
        raise ValueError(f"{name} must be an integer >= 3")
    return int(numeric)


def _planet_count(value: int) -> int:
    if isinstance(value, bool):
        raise ValueError("planet_count must be a positive integer")
    numeric = _finite(value, "planet_count")
    if not numeric.is_integer() or numeric < 1:
        raise ValueError("planet_count must be a positive integer")
    return int(numeric)


def _pressure_angle(value: float) -> tuple[float, float]:
    degrees = _finite(value, "pressure_angle_deg")
    if not 0.0 < degrees < 90.0:
        raise ValueError("pressure_angle_deg must be between 0 and 90 degrees")
    return degrees, math.radians(degrees)


def involute(angle_rad: float) -> float:
    """Return the involute function ``tan(angle) - angle``.

    The gear formulas use the physical branch ``0 <= angle < pi/2``.
    """

    angle = _finite(angle_rad, "angle_rad")
    if not 0.0 <= angle < math.pi / 2.0:
        raise ValueError("angle_rad must satisfy 0 <= angle < pi/2")
    return math.tan(angle) - angle


def _inverse_involute(value: float) -> float:
    """Invert :func:`involute` on its monotonic physical branch."""

    target = _finite(value, "involute value")
    if target < -1e-14:
        raise ValueError("involute value has no non-negative physical solution")
    if target <= 0.0:
        return 0.0

    lo = 0.0
    hi = math.pi / 2.0 - 1e-12
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if math.tan(mid) - mid < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


@dataclass(frozen=True)
class GearMetrics:
    """Standard full-depth, zero-profile-shift external gear dimensions."""

    module_mm: float
    teeth: int
    pressure_angle_deg: float
    pressure_angle_rad: float
    pitch_radius_mm: float
    base_radius_mm: float
    addendum_radius_mm: float
    root_radius_mm: float
    circular_pitch_mm: float
    base_pitch_mm: float
    tooth_thickness_mm: float
    undercut_limit_teeth: float

    @property
    def pitch_diameter_mm(self) -> float:
        return 2.0 * self.pitch_radius_mm

    @property
    def outside_diameter_mm(self) -> float:
        return 2.0 * self.addendum_radius_mm

    @property
    def root_diameter_mm(self) -> float:
        return 2.0 * self.root_radius_mm


def gear_metrics(
    module_mm: float,
    teeth: int,
    pressure_angle_deg: float = 20.0,
) -> GearMetrics:
    """Return validated standard full-depth, zero-shift spur-gear metrics.

    The proportions match the gear3d reference: addendum ``m`` and dedendum
    ``1.25*m``.  ``undercut_limit_teeth`` is the zero-shift full-depth threshold
    ``2 / sin(alpha)^2``; it is a design warning, not a hard rejection.
    """

    module = _module(module_mm)
    count = _teeth(teeth)
    pressure_deg, alpha = _pressure_angle(pressure_angle_deg)
    pitch_radius = module * count / 2.0
    root_radius = pitch_radius - 1.25 * module
    if root_radius <= 0.0:
        raise ValueError("gear root radius must be positive")
    circular_pitch = math.pi * module
    return GearMetrics(
        module_mm=module,
        teeth=count,
        pressure_angle_deg=pressure_deg,
        pressure_angle_rad=alpha,
        pitch_radius_mm=pitch_radius,
        base_radius_mm=pitch_radius * math.cos(alpha),
        addendum_radius_mm=pitch_radius + module,
        root_radius_mm=root_radius,
        circular_pitch_mm=circular_pitch,
        base_pitch_mm=circular_pitch * math.cos(alpha),
        tooth_thickness_mm=circular_pitch / 2.0,
        undercut_limit_teeth=2.0 / (math.sin(alpha) ** 2),
    )


def zero_shift_center_distance(
    module_mm: float,
    teeth_a: int,
    teeth_b: int,
) -> float:
    """Reference center distance for an external zero-shift gear pair."""

    module = _module(module_mm)
    za = _teeth(teeth_a, "teeth_a")
    zb = _teeth(teeth_b, "teeth_b")
    return module * (za + zb) / 2.0


def operating_pressure_angle(
    teeth_a: int,
    teeth_b: int,
    shift_a: float = 0.0,
    shift_b: float = 0.0,
    pressure_angle_deg: float = 20.0,
) -> float:
    """Return the operating pressure angle in radians for two profile shifts.

    ``shift_a`` and ``shift_b`` are dimensionless profile-shift coefficients.
    The exact involute relation is used rather than the common ``m*x`` linear
    center-distance approximation.
    """

    za = _teeth(teeth_a, "teeth_a")
    zb = _teeth(teeth_b, "teeth_b")
    _, alpha = _pressure_angle(pressure_angle_deg)
    xa = _finite(shift_a, "shift_a")
    xb = _finite(shift_b, "shift_b")
    target = involute(alpha) + 2.0 * math.tan(alpha) * (xa + xb) / (za + zb)
    return _inverse_involute(target)


def shifted_center_distance(
    module_mm: float,
    teeth_a: int,
    teeth_b: int,
    shift_a: float = 0.0,
    shift_b: float = 0.0,
    pressure_angle_deg: float = 20.0,
) -> float:
    """Exact operating center distance for an external shifted gear pair."""

    reference = zero_shift_center_distance(module_mm, teeth_a, teeth_b)
    _, alpha = _pressure_angle(pressure_angle_deg)
    alpha_w = operating_pressure_angle(
        teeth_a,
        teeth_b,
        shift_a,
        shift_b,
        pressure_angle_deg,
    )
    return reference * math.cos(alpha) / math.cos(alpha_w)


def profile_shift_sum_for_center_distance(
    module_mm: float,
    teeth_a: int,
    teeth_b: int,
    target_center_mm: float,
    pressure_angle_deg: float = 20.0,
) -> float:
    """Solve ``x_a + x_b`` for an exact target external center distance."""

    reference = zero_shift_center_distance(module_mm, teeth_a, teeth_b)
    za = _teeth(teeth_a, "teeth_a")
    zb = _teeth(teeth_b, "teeth_b")
    _, alpha = _pressure_angle(pressure_angle_deg)
    target = _finite(target_center_mm, "target_center_mm")
    base_center = reference * math.cos(alpha)
    if target < base_center - 1e-12:
        raise ValueError(
            "target_center_mm is below the pair's base-circle center distance"
        )
    if target <= 0.0:
        raise ValueError("target_center_mm must be greater than zero")
    ratio = min(1.0, base_center / target)
    alpha_w = math.acos(ratio)
    return (
        (involute(alpha_w) - involute(alpha))
        * (za + zb)
        / (2.0 * math.tan(alpha))
    )


def equal_profile_shift_for_center_distance(
    module_mm: float,
    teeth_a: int,
    teeth_b: int,
    target_center_mm: float,
    pressure_angle_deg: float = 20.0,
) -> float:
    """Return the equal coefficient ``x`` to apply to both gears.

    The solution satisfies ``shift_a == shift_b == x``.  Profile shift can make
    the tooth form impractical even when the center-distance math closes, so the
    caller must still validate tooth thickness, undercut, and tip geometry.
    """

    return profile_shift_sum_for_center_distance(
        module_mm,
        teeth_a,
        teeth_b,
        target_center_mm,
        pressure_angle_deg,
    ) / 2.0


def external_gear_ratio(driver_teeth: int, driven_teeth: int) -> float:
    """Return driven/driver angular-speed ratio for an external pair."""

    driver = _teeth(driver_teeth, "driver_teeth")
    driven = _teeth(driven_teeth, "driven_teeth")
    return -driver / driven


def internal_gear_ratio(pinion_teeth: int, ring_teeth: int) -> float:
    """Return ring/pinion speed ratio for a pinion driving an internal ring."""

    pinion = _teeth(pinion_teeth, "pinion_teeth")
    ring = _teeth(ring_teeth, "ring_teeth")
    if ring <= pinion:
        raise ValueError("ring_teeth must be greater than pinion_teeth")
    return pinion / ring


def tooth_phase_at(phase: float, direction: float, teeth: int) -> float:
    """Tooth phase in ``[0, 1)`` seen along a world-space direction.

    Zero is a tooth center and ``0.5`` is a gap center.
    """

    phase = _finite(phase, "phase")
    direction = _finite(direction, "direction")
    count = _teeth(teeth)
    pitch = TAU / count
    return ((direction - phase) % pitch) / pitch


def _teeth_sequence(teeth: Iterable[int]) -> tuple[int, ...]:
    result = tuple(_teeth(value, f"teeth[{index}]") for index, value in enumerate(teeth))
    if not result:
        raise ValueError("teeth must contain at least one gear")
    return result


def spur_train_phases(teeth: Iterable[int]) -> tuple[float, ...]:
    """Static tooth-in-gap phases for a colinear external spur train."""

    counts = _teeth_sequence(teeth)
    phases = [0.0]
    for index in range(1, len(counts)):
        pitch = TAU / counts[index]
        previous = tooth_phase_at(phases[index - 1], 0.0, counts[index - 1])
        target = (0.5 - previous) % 1.0
        phases.append(math.pi - target * pitch)
    return tuple(phases)


def spur_gear_angle(
    index: int,
    driver_angle: float,
    teeth: Sequence[int],
    phases: Sequence[float] | None = None,
) -> float:
    """Absolute angle of one gear in a colinear external spur train."""

    counts = _teeth_sequence(teeth)
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError("index must be an integer")
    if not 0 <= index < len(counts):
        raise IndexError("gear index out of range")
    theta = _finite(driver_angle, "driver_angle")
    resolved_phases = spur_train_phases(counts) if phases is None else tuple(phases)
    if len(resolved_phases) != len(counts):
        raise ValueError("phases must have one entry per gear")
    resolved_phases = tuple(
        _finite(phase, f"phases[{phase_index}]")
        for phase_index, phase in enumerate(resolved_phases)
    )
    phase = resolved_phases[index]
    sign = 1.0 if index % 2 == 0 else -1.0
    return phase + sign * counts[0] / counts[index] * theta


@dataclass(frozen=True)
class PlanetaryGeometry:
    module_mm: float
    pressure_angle_deg: float
    sun_teeth: int
    planet_teeth: int
    ring_teeth: int
    planet_count: int
    sun_pitch_radius_mm: float
    planet_pitch_radius_mm: float
    ring_pitch_radius_mm: float
    planet_center_radius_mm: float
    spacing_index: float
    equally_spaced: bool


def planetary_spacing(
    sun_teeth: int,
    ring_teeth: int,
    planet_count: int,
) -> float:
    """Assembly index ``(z_sun + z_ring) / planet_count``.

    Equally angular-spaced planets all share a compatible tooth phase exactly
    when this value is an integer.
    """

    sun = _teeth(sun_teeth, "sun_teeth")
    ring = _teeth(ring_teeth, "ring_teeth")
    count = _planet_count(planet_count)
    if ring <= sun:
        raise ValueError("ring_teeth must be greater than sun_teeth")
    return (sun + ring) / count


def planetary_geometry(
    module_mm: float,
    sun_teeth: int,
    planet_teeth: int,
    planet_count: int = 3,
    pressure_angle_deg: float = 20.0,
) -> PlanetaryGeometry:
    """Return standard sun/planet/ring tooth closure and mounting geometry."""

    module = _module(module_mm)
    sun = _teeth(sun_teeth, "sun_teeth")
    planet = _teeth(planet_teeth, "planet_teeth")
    count = _planet_count(planet_count)
    pressure_deg, _ = _pressure_angle(pressure_angle_deg)
    ring = sun + 2 * planet
    spacing = planetary_spacing(sun, ring, count)
    nearest = round(spacing)
    return PlanetaryGeometry(
        module_mm=module,
        pressure_angle_deg=pressure_deg,
        sun_teeth=sun,
        planet_teeth=planet,
        ring_teeth=ring,
        planet_count=count,
        sun_pitch_radius_mm=module * sun / 2.0,
        planet_pitch_radius_mm=module * planet / 2.0,
        ring_pitch_radius_mm=module * ring / 2.0,
        planet_center_radius_mm=module * (sun + planet) / 2.0,
        spacing_index=spacing,
        equally_spaced=math.isclose(spacing, nearest, abs_tol=1e-12),
    )


@dataclass(frozen=True)
class PlanetaryAngles:
    """Absolute member angles for a simple planetary gearset."""

    sun: float
    ring: float
    carrier: float
    planet_spin: float
    ring_teeth: int


def planetary_angles(
    driver_angle: float,
    sun_teeth: int,
    planet_teeth: int,
    fixed: str = "ring",
) -> PlanetaryAngles:
    """Solve a simple planetary set with one fixed member.

    ``fixed='ring'`` and ``fixed='carrier'`` treat the sun as input.
    ``fixed='sun'`` treats the carrier as input.  ``planet_spin`` is the
    planet's absolute spin about its own center, not its orbital angle.
    """

    theta = _finite(driver_angle, "driver_angle")
    sun_teeth_i = _teeth(sun_teeth, "sun_teeth")
    planet_teeth_i = _teeth(planet_teeth, "planet_teeth")
    ring_teeth = sun_teeth_i + 2 * planet_teeth_i
    if fixed == "ring":
        ring = 0.0
        sun = theta
        carrier = theta * sun_teeth_i / (sun_teeth_i + ring_teeth)
    elif fixed == "carrier":
        carrier = 0.0
        sun = theta
        ring = -theta * sun_teeth_i / ring_teeth
    elif fixed == "sun":
        sun = 0.0
        carrier = theta
        ring = theta * (sun_teeth_i + ring_teeth) / ring_teeth
    else:
        raise ValueError("fixed must be 'ring', 'carrier', or 'sun'")

    planet_spin = carrier - (sun_teeth_i / planet_teeth_i) * (sun - carrier)
    return PlanetaryAngles(
        sun=sun,
        ring=ring,
        carrier=carrier,
        planet_spin=planet_spin,
        ring_teeth=ring_teeth,
    )


__all__ = [
    "GearMetrics",
    "PlanetaryAngles",
    "PlanetaryGeometry",
    "equal_profile_shift_for_center_distance",
    "external_gear_ratio",
    "gear_metrics",
    "internal_gear_ratio",
    "involute",
    "operating_pressure_angle",
    "planetary_angles",
    "planetary_geometry",
    "planetary_spacing",
    "profile_shift_sum_for_center_distance",
    "shifted_center_distance",
    "spur_gear_angle",
    "spur_train_phases",
    "tooth_phase_at",
    "zero_shift_center_distance",
]
