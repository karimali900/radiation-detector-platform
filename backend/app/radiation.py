"""Radiation physics calculations used by the platform.

All conversions are calibration-dependent. Values below are reasonable
defaults for a J305/SBM-20 Geiger-Muller tube (the most common hobby-grade
tube). Real deployments MUST use per-device calibration factors.

References for calibration values and thresholds:
  - SBM-20 conversion derivation: iot-devices.com.ua (technical note,
    "How to calculate the conversion factor for Geiger tube SBM20")
  - Background dose rates: UNSCEAR FAQ (unscear.org), IAEA bulletin
    31-2 (world average ~2.4 mSv/yr, external gamma 0.06-0.2 uSv/h)
  - Protective action / OIL levels: IAEA EPR-NPP-OILs-2017 (OIL3 = 1 uSv/h,
    OIL2 = 100 uSv/h, OIL1 = 1000 uSv/h); IAEA TECDOC-1162 (safety perimeter
    at 100 uSv/h)
  - Gamma energies: IAEA XGAMMA decay-data standards (nds.iaea.org),
    PDG "Commonly Used Radioactive Sources" (pdg.lbl.gov)
"""
import math
from app.config import get_settings

settings = get_settings()

# Physics / unit constants
CPM_PER_CPS = 60.0

# Well-known tube conversion factors, uSv/h per CPM.
# Sources: GM tube datasheets (SBM-20, LND-712, J305, M4011) as compiled by
# iot-devices.com.ua, DIYGeiger (sites.google.com/site/diygeigercounter),
# and Blinky's Lab conversion-factor tables.
TUBE_CONVERSION_FACTORS = {
    "sbm20_cs137": 0.00570,   # SBM-20 calibrated vs Cs-137 (most common web value)
    "sbm20_co60": 0.00664,    # SBM-20 calibrated vs Co-60
    "sbm20_ra226": 0.00504,   # SBM-20 calibrated vs Ra-226
    "sbm19": 0.00150,         # SBM-19 (larger tube, ~650-800 CPM per uSv/h)
    "lnd712": 0.00812,        # LND-712 vs Co-60 (123.14 CPM per uSv/h)
    "m4011": 0.00650,         # Chinese M4011 (~153.8 CPM per uSv/h)
    "si29bg": 0.00820,        # SI-29BG Russian tube
}

# Gamma-ray energies (keV) of commonly monitored nuclides.
# Reference: IAEA XGAMMA standards (nds.iaea.org/xgamma_standards),
# PDG 2021 "Commonly Used Radioactive Sources" (pdg.lbl.gov),
# and INL Gamma-Ray Spectrum Catalogue (inl.gov/gamma-ray).
ISOTOPE_GAMMA_ENERGIES = {
    "Am-241":   [59.5],
    "I-131":    [284.3, 364.5, 637.0, 723.3],
    "Ba-133":   [302.9, 356.0, 383.9],
    "Cs-134":   [563.2, 569.3, 604.7, 795.8],
    "Cs-137":   [661.7],
    "Na-22":    [511.0, 1274.5],
    "Co-60":    [1173.2, 1332.5],
    "Tc-99m":   [140.5],
    "K-40":     [1460.8],
    "Ra-226":   [186.2],                    # parent line
    "Pb-214":   [295.2, 351.9],             # Ra-226 progeny
    "Bi-214":   [609.3, 1120.3, 1764.5],    # Ra-226 progeny
    "Ac-228":   [338.5, 463.0, 911.0],      # Th-232 progeny
    "Tl-208":   [583.1, 2614.5],            # Th-232 progeny
    "U-235":    [143.8, 185.7],
}


def cpm_to_usv_per_hour(cpm: float, factor: float | None = None) -> float:
    """Convert counts per minute to dose rate (uSv/h).

    Common conversion factors (uSv/h per CPM):
      - SBM-20 / J305 GM tube: ~0.0057 (based on Cs-137)
      - Scintillator (NaI): depends heavily on tube size
      - Si-PIN / CZT semiconductor: calibrated per detector
    """
    f = factor or settings.DEFAULT_CPM_TO_USV_FACTOR
    return cpm * f


def cpm_to_cps(cpm: float) -> float:
    return cpm / CPM_PER_CPS


def dead_time_corrected_cpm(cpm: float, dead_time_us: float | None = None) -> float:
    """Correct measured CPM for detector dead-time (paralyzable-free model).

    n_true = n_measured / (1 - n_measured * tau)
    where tau = dead time per count.
    """
    dt = dead_time_us if dead_time_us is not None else settings.DEAD_TIME_US
    tau_seconds = dt * 1e-6
    cps = cpm_to_cps(cpm)
    if cps * tau_seconds >= 1.0:
        return float("inf")  # Detector saturated
    corrected_cps = cps / (1.0 - cps * tau_seconds)
    return corrected_cps * CPM_PER_CPS


def usv_to_mrem(usv: float) -> float:
    """Convert uSv to millirem (1 rem = 10 mSv)."""
    return usv * 0.1


def usv_to_rem(usv: float) -> float:
    return usv / 10000.0


def dose_accumulate(usv_per_hour: float, seconds: float) -> float:
    """Accumulated dose in uSv over a time period."""
    return usv_per_hour * (seconds / 3600.0)


def background_dose_rate_limits() -> dict:
    """Reference dose-rate bands for human exposure guidance (uSv/h).

    Bands are aligned to circulating IAEA operational intervention levels
    (EPR-NPP-OILs-2017) and normal background (~0.06-0.3 uSv/h external):
      - safe:     < 0.5      normal background / surrounding dose
      - elevated: 0.5 - 1.0  above background (OIL3 threshold = 1 uSv/h)
      - high:     1.0 - 100  monitoring band (OIL2 safety perimeter = 100 uSv/h)
      - extreme:  >= 100     protective action needed (shelter / avoid area)
    """
    return {
        "normal_background": {"min": 0.0, "max": 0.5, "label": "Normal background"},
        "elevated": {"min": 0.5, "max": 1.0, "label": "Elevated - monitor (OIL3)"},
        "high": {"min": 1.0, "max": 100.0, "label": "HIGH - avoid area (OIL2)"},
        "extreme": {"min": 100.0, "max": 99999.0, "label": "EXTREME - immediate action (OIL1)"},
    }


def classify_dose_rate(usv_per_hour: float) -> str:
    """Classify a dose-rate reading into a severity band."""
    bands = background_dose_rate_limits()
    if usv_per_hour < bands["normal_background"]["max"]:
        return "safe"
    elif usv_per_hour < bands["elevated"]["max"]:
        return "elevated"
    elif usv_per_hour < bands["high"]["max"]:
        return "high"
    return "extreme"


def identify_isotopes(detected_kev: list, resolution_kev: float = 20.0) -> list:
    """Suggest likely nuclides from a list of measured gamma energies (keV).

    Matches each detected peak against the XGAMMA/PDG reference library
    within a resolution window (default 20 keV - sensible for a NaI(Tl)
    scintillator; ~2-5 keV for a good CZT/Si-PIN detector).

    Returns list of dicts: {"nuclide", "energy_kev", "expected_kev", "delta_kev"}
    """
    matches = []
    for ev in detected_kev:
        for nuclide, lines in ISOTOPE_GAMMA_ENERGIES.items():
            for ref in lines:
                if abs(ev - ref) <= resolution_kev:
                    matches.append({
                        "nuclide": nuclide,
                        "energy_kev": ev,
                        "matched_kev": ref,
                        "delta_kev": round(ev - ref, 1),
                    })
    return matches


def suspected_isotope_energy(spectrum_bins: list) -> list:
    """Very rough peak-picking over an energy spectrum (channels).

    Returns list of (channel, counts). Real isotope ID requires an
    energy calibration (channel -> keV) and library matching - this
    only flags local maxima worth attention.
    """
    import numpy as np
    arr = np.array(spectrum_bins, dtype=float)
    if arr.size < 3:
        return []
    peaks = []
    for i in range(1, arr.size - 1):
        if arr[i] > arr[i - 1] and arr[i] > arr[i + 1]:
            if arr[i] > 0:
                peaks.append((int(i), float(arr[i])))
    # Sort by height descending
    peaks.sort(key=lambda x: x[1], reverse=True)
    return peaks[:8]