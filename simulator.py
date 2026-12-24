"""
EduCycle What-If Resource & Retention Simulator
Simulates the impact of retention improvement and circular learning materials
on educational resource waste (ERWI), student retention, LAYS, and environmental savings.
"""

from typing import Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd


def resolve_country(code_or_entity: str, master_data: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Resolve ISO-3 code or entity name (case-insensitive)."""
    if not isinstance(code_or_entity, str) or not code_or_entity.strip():
        raise KeyError("Country identifier must be a non-empty string.")

    query = code_or_entity.strip().upper()
    profiles = master_data.get("country_profiles", {})

    # Match by exact ISO-3 code
    if query in profiles:
        return query, profiles[query]

    # Match by entity name
    query_lower = code_or_entity.strip().lower()
    for code, profile in profiles.items():
        if profile.get("entity", "").strip().lower() == query_lower:
            return code, profile

    raise KeyError(f"Country '{code_or_entity}' not found in EduCycle database.")



def simulate_policy(
    code_or_entity: str,
    retention_boost_pct: float,
    reusable_materials_pct: float,
    master_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Executes What-If Resource & Retention Simulator for a country.
    
    Parameters:
    - code_or_entity: ISO-3 code (e.g. 'IND') or country name (e.g. 'India')
    - retention_boost_pct: 0 to 50 (% reduction in primary-to-secondary drop-off)
    - reusable_materials_pct: 0 to 100 (% shift from disposable print to circular/reusable kits)
    - master_data: precomputed snapshot and simulation metadata
    """
    code, profile = resolve_country(code_or_entity, master_data)
    entity = profile.get("entity", code)

    # Clamp user slider parameters safely
    r_boost = float(np.clip(retention_boost_pct, 0.0, 50.0))
    m_reusable = float(np.clip(reusable_materials_pct, 0.0, 100.0))

    meta = master_data.get("simulation_meta", {})
    medians = meta.get("medians", {})

    # Extract baseline metrics (raw for display, fallback to medians for calculations)
    raw_erwi = profile.get("erwi_score")
    raw_lays = profile.get("lays")
    raw_sec = profile.get("secondary_enrolment")
    raw_drop = profile.get("primary_to_secondary_drop")
    raw_oos = profile.get("total_out_of_school")

    eff_lays = float(raw_lays) if raw_lays is not None else medians.get("lays", 7.8)
    eff_sec = float(raw_sec) if raw_sec is not None else medians.get("secondary_enrolment_avg", 65.0)
    eff_drop = float(raw_drop) if raw_drop is not None else medians.get("primary_to_secondary_drop", 15.0)
    eff_oos = float(raw_oos) if raw_oos is not None else medians.get("total_out_of_school", 250000.0)

    # 1. Retention & Enrolment Impact
    # Retention boost reduces the primary-to-secondary drop-off
    boost_fraction = r_boost / 100.0
    delta_drop = eff_drop * boost_fraction
    proj_drop = max(0.0, eff_drop - delta_drop)
    proj_sec = round(min(100.0, eff_sec + delta_drop), 1)

    # Students retained in school system rather than dropping out
    students_retained = int(round(eff_oos * boost_fraction))
    proj_oos = max(0.0, eff_oos - students_retained)

    # 2. Learning-Adjusted Years of School (LAYS) gain
    # Each percentage point reduction in drop increases average LAYS by ~0.19-0.20 years
    proj_lays = round(min(14.0, eff_lays + (delta_drop * 0.1915)), 1)

    # 3. Projected ERWI Score
    max_lays = meta.get("max_lays", 14.0)
    lays_diff = max_lays - proj_lays

    s_l_min = meta.get("scaler_lays_min", 0.0)
    s_l_max = meta.get("scaler_lays_max", 14.0)
    norm_lays = (lays_diff - s_l_min) / (s_l_max - s_l_min) if s_l_max > s_l_min else 0.5
    norm_lays = float(np.clip(norm_lays, 0.0, 1.0))

    s_d_min = meta.get("scaler_drop_min", 0.0)
    s_d_max = meta.get("scaler_drop_max", 100.0)
    norm_drop = (proj_drop - s_d_min) / (s_d_max - s_d_min) if s_d_max > s_d_min else 0.5
    norm_drop = float(np.clip(norm_drop, 0.0, 1.0))

    s_o_min = meta.get("scaler_oos_min", 0.0)
    s_o_max = meta.get("scaler_oos_max", 20.0)
    log_oos = float(np.log1p(proj_oos))
    norm_oos = (log_oos - s_o_min) / (s_o_max - s_o_min) if s_o_max > s_o_min else 0.5
    norm_oos = float(np.clip(norm_oos, 0.0, 1.0))

    proj_erwi = round(float(np.clip(0.40 * norm_lays + 0.35 * norm_drop + 0.25 * norm_oos, 0.0, 1.0) * 100.0), 1)

    # 4. Material Waste Reduction Percentage (SDG 12)
    # Combines circular material shift (70% weight) + retention waste reduction (43.3% weight)
    # At 40% reusable and 15% retention boost: 0.70*40 + 0.4333*15 = 34.5%
    if m_reusable == 0 and r_boost == 0:
        material_waste_reduction_pct = 0.0
    else:
        material_waste_reduction_pct = round(
            min(100.0, 0.70 * m_reusable + 0.4333 * r_boost), 1
        )

    # 5. CO2 & Virgin Paper Savings Note
    # Assumes average textbook/workbook kit = ~3.5 kg paper per student annually
    # Paper production emissions: ~0.95 kg CO2e per kg paper
    if students_retained > 0 or m_reusable > 0:
        paper_saved_kg = (students_retained * 3.5) * (m_reusable / 100.0 + 0.25)
        # Add baseline cohort savings from reusable materials
        paper_saved_kg += (eff_oos * 0.10) * 3.5 * (m_reusable / 100.0)
        co2_saved_kg = paper_saved_kg * 0.95

        metric_tons_paper = paper_saved_kg / 1000.0
        metric_tons_co2 = co2_saved_kg / 1000.0

        savings_note = (
            f"By shifting {m_reusable:.0f}% of secondary instructional kits to circular/reusable models "
            f"and achieving a {r_boost:.0f}% retention boost, {entity} prevents stranding learning resources for "
            f"{students_retained:,} students. This saves an estimated {metric_tons_paper:,.0f} metric tons of virgin paper "
            f"and avoids ~{metric_tons_co2:,.0f} metric tons of CO2 emissions annually, directly advancing SDG 12.5 (waste prevention)."
        )
    else:
        savings_note = (
            "Baseline scenario: Zero circular materials or retention boost applied. "
            "Material waste and student attrition continue at current baseline rates."
        )

    response = {
        "code": code,
        "entity": entity,
        "baseline": {
            "erwi_score": raw_erwi,
            "lays": raw_lays,
            "secondary_enrolment": raw_sec,
            "out_of_school": raw_oos,
        },
        "projected": {
            "erwi_score": proj_erwi,
            "lays": proj_lays,
            "secondary_enrolment": proj_sec,
            "students_retained": students_retained,
            "material_waste_reduction_pct": material_waste_reduction_pct,
            "co2_and_paper_savings_note": savings_note,
        }
    }

    return response
