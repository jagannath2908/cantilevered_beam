import math
from typing import Iterable, List

import numpy as np

# Dimensionless eigenvalues for a cantilever beam (Euler-Bernoulli theory).
BETA_VALUES = np.array([1.87510407, 4.69409113, 7.85475744], dtype=float)

# Default beam and response settings used for the frequency-to-force model.
REFERENCE_BEAM = {
    "length_m": 0.8,
    "width_m": 0.03,
    "thickness_m": 0.006,
    "youngs_modulus_gpa": 200.0,
    "density_kg_m3": 7850.0,
    "damping_ratio": 0.02,
    "tip_displacement_mm": 1.0,
}


def natural_frequencies_hz(
    length_m: float,
    width_m: float,
    thickness_m: float,
    youngs_modulus_gpa: float,
    density_kg_m3: float,
    modes: Iterable[int] = (1, 2, 3),
) -> List[float]:
    """Compute natural frequencies for selected cantilever bending modes."""
    if length_m <= 0 or width_m <= 0 or thickness_m <= 0:
        raise ValueError("Beam dimensions must be positive.")
    if youngs_modulus_gpa <= 0 or density_kg_m3 <= 0:
        raise ValueError("Material properties must be positive.")

    e_pa = youngs_modulus_gpa * 1e9
    area = width_m * thickness_m
    inertia = (width_m * thickness_m**3) / 12.0

    base = math.sqrt((e_pa * inertia) / (density_kg_m3 * area))
    prefactor = 1.0 / (2.0 * math.pi * (length_m**2))

    result: List[float] = []
    for mode in modes:
        if mode < 1 or mode > len(BETA_VALUES):
            raise ValueError("Supported modes are 1 to 3.")
        beta = BETA_VALUES[mode - 1]
        freq = (beta**2) * prefactor * base
        result.append(float(freq))
    return result


def constraint_force_n(
    frequency_hz: float,
    length_m: float,
    width_m: float,
    thickness_m: float,
    youngs_modulus_gpa: float,
    density_kg_m3: float,
    damping_ratio: float = 0.02,
    tip_displacement_mm: float = 1.0,
) -> float:
    """Estimate harmonic constraint force amplitude for target tip displacement."""
    if frequency_hz <= 0:
        raise ValueError("frequency_hz must be positive.")
    if damping_ratio < 0:
        raise ValueError("damping_ratio must be non-negative.")
    if tip_displacement_mm <= 0:
        raise ValueError("tip_displacement_mm must be positive.")

    f1_hz = natural_frequencies_hz(
        length_m,
        width_m,
        thickness_m,
        youngs_modulus_gpa,
        density_kg_m3,
        modes=(1,),
    )[0]
    omega_n = 2.0 * math.pi * f1_hz
    omega = 2.0 * math.pi * frequency_hz

    area = width_m * thickness_m
    total_mass = density_kg_m3 * area * length_m
    modal_mass = 0.236 * total_mass
    modal_stiffness = modal_mass * (omega_n**2)
    modal_damping = 2.0 * damping_ratio * modal_mass * omega_n
    tip_displacement_m = tip_displacement_mm / 1000.0

    dynamic_term = modal_stiffness - modal_mass * (omega**2)
    damping_term = modal_damping * omega
    force = tip_displacement_m * math.sqrt(dynamic_term**2 + damping_term**2)
    return float(force)


def reference_constraint_force_n(frequency_hz: float) -> float:
    """Constraint force for the reference cantilever used by the web app."""
    return constraint_force_n(
        frequency_hz=frequency_hz,
        length_m=REFERENCE_BEAM["length_m"],
        width_m=REFERENCE_BEAM["width_m"],
        thickness_m=REFERENCE_BEAM["thickness_m"],
        youngs_modulus_gpa=REFERENCE_BEAM["youngs_modulus_gpa"],
        density_kg_m3=REFERENCE_BEAM["density_kg_m3"],
        damping_ratio=REFERENCE_BEAM["damping_ratio"],
        tip_displacement_mm=REFERENCE_BEAM["tip_displacement_mm"],
    )
