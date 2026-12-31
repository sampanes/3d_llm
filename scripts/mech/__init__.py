"""Pure mechanism geometry and kinematics helpers.

These modules are safe to import without Blender.  ``carve.cutter_mesh`` is the
one optional Blender bridge and imports ``bpy``/``bmesh`` only when invoked.
"""

from . import carve, geneva
from .gear_math import (
    GearMetrics,
    PlanetaryAngles,
    PlanetaryGeometry,
    equal_profile_shift_for_center_distance,
    external_gear_ratio,
    gear_metrics,
    internal_gear_ratio,
    involute,
    operating_pressure_angle,
    planetary_angles,
    planetary_geometry,
    planetary_spacing,
    profile_shift_sum_for_center_distance,
    shifted_center_distance,
    spur_gear_angle,
    spur_train_phases,
    tooth_phase_at,
    zero_shift_center_distance,
)

__all__ = [
    "GearMetrics",
    "PlanetaryAngles",
    "PlanetaryGeometry",
    "carve",
    "equal_profile_shift_for_center_distance",
    "external_gear_ratio",
    "gear_metrics",
    "geneva",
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
