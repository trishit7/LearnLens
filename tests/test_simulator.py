"""
Comprehensive Simulator & Policy Impact Verification Script for EduCycle
Verifies mathematical correctness, boundary bounds, monotonicity, and SDG 12 impact calculations.
"""

import sys
import os
import json

# Ensure project root is in sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from simulator import simulate_policy, resolve_country

def run_tests():
    data_path = os.path.join(ROOT_DIR, "processed", "countries_data.json")
    with open(data_path, "r", encoding="utf-8") as f:
        master_data = json.load(f)

    print("Loaded master data with", len(master_data["country_profiles"]), "countries.\n")

    # 1. Test Country Resolution
    code, p = resolve_country("IND", master_data)
    assert code == "IND" and p["entity"] == "India"
    code2, p2 = resolve_country("india", master_data)
    assert code2 == "IND"
    code3, p3 = resolve_country("Finland", master_data)
    assert code3 == "FIN"
    print("✓ Country resolution (case-insensitive ISO-3 and names) verified.")

    # 2. Test Simulation Scenarios across Tiers
    test_cases = [
        ("IND", 15.0, 40.0),   # Retention Cliff
        ("NGA", 20.0, 50.0),   # Quality Deficit
        ("AFG", 10.0, 30.0),   # Access Deficit
        ("FIN", 5.0, 80.0),    # Benchmark Leader
    ]

    for c, ret, reu in test_cases:
        res = simulate_policy(c, ret, reu, master_data)
        base = res["baseline"]
        proj = res["projected"]

        # Assertions
        assert proj["material_waste_reduction_pct"] > 0
        assert proj["secondary_enrolment"] >= (base["secondary_enrolment"] or 0)
        assert proj["erwi_score"] <= (base["erwi_score"] or 100)
        assert proj["lays"] >= (base["lays"] or 0)
        assert proj["students_retained"] >= 0
        assert "SDG 12" in proj["co2_and_paper_savings_note"]

        print(f"✓ Country {res['entity']} ({res['code']}) Simulation: "
              f"Retention +{ret}%, Reusable {reu}% -> Waste cut: {proj['material_waste_reduction_pct']}%, "
              f"Students Retained: {proj['students_retained']:,}, ERWI: {base['erwi_score']} -> {proj['erwi_score']}")

    # 3. Test Monotonicity: Higher retention boost should yield higher students retained and lower ERWI
    res_low = simulate_policy("IND", 10.0, 20.0, master_data)
    res_high = simulate_policy("IND", 30.0, 60.0, master_data)
    assert res_high["projected"]["students_retained"] > res_low["projected"]["students_retained"]
    assert res_high["projected"]["erwi_score"] < res_low["projected"]["erwi_score"]
    assert res_high["projected"]["material_waste_reduction_pct"] > res_low["projected"]["material_waste_reduction_pct"]
    print("✓ Simulator monotonicity strictly verified (higher intervention = greater impact & lower waste).")

    # 4. Zero Boundary Test
    res_zero = simulate_policy("IND", 0.0, 0.0, master_data)
    assert res_zero["projected"]["material_waste_reduction_pct"] == 0.0
    assert res_zero["projected"]["students_retained"] == 0
    print("✓ Zero boundary condition verified (0% boost = 0 waste cut, 0 retained).")

    # 5. Maximum Allowable Boundary Test (50% boost, 100% reusable)
    res_max = simulate_policy("IND", 50.0, 100.0, master_data)
    assert res_max["projected"]["material_waste_reduction_pct"] > 80.0
    assert res_max["projected"]["secondary_enrolment"] <= 100.0
    print(f"✓ Max boundary condition verified: {res_max['projected']['material_waste_reduction_pct']}% waste cut.")

    print("\n=======================================================")
    print("ALL SIMULATOR COMPREHENSIVE CHECKS PASSED SUCCESSFULLY!")
    print("=======================================================")

if __name__ == "__main__":
    run_tests()
