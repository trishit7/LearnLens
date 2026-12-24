import json
import os

def generate():
    data_path = os.path.join("processed", "countries_data.json")
    with open(data_path, "r", encoding="utf-8") as f:
        master = json.load(f)

    profiles = master.get("country_profiles", {})
    summary = master.get("global_summary", {})
    
    countries_list = []
    for p in profiles.values():
        c_item = {
            "code": p.get("code"),
            "entity": p.get("entity"),
            "erwi_score": p.get("erwi_score"),
            "lays": p.get("lays"),
            "primary_enrolment": p.get("primary_enrolment"),
            "secondary_enrolment": p.get("secondary_enrolment"),
            "primary_to_secondary_drop": p.get("primary_to_secondary_drop"),
            "total_out_of_school": p.get("total_out_of_school"),
            "gender_parity_gap": p.get("gender_parity_gap"),
            "cluster_tier": p.get("cluster_tier"),
            "risk_level": p.get("risk_level"),
        }
        countries_list.append(c_item)

    top_priority = sorted(
        countries_list,
        key=lambda x: (x.get("erwi_score") or 0.0),
        reverse=True
    )[:10]

    country_details = {}
    for code, prof in profiles.items():
        prof_copy = dict(prof)
        if "female_oos_share" not in prof_copy:
            prof_copy["female_oos_share"] = prof_copy.get("female_out_of_school_share")
        
        country_details[code] = {
            "profile": prof_copy,
            "history": master.get("history_records", {}).get(code, {
                "basic_edu": [], "enrolment": [], "out_of_school": [], "lays": []
            }),
            "forecast": master.get("forecast_records", {}).get(code, {
                "secondary_enrolment": [], "out_of_school": []
            }),
            "sdg12_plan": master.get("sdg12_records", {}).get(code, {
                "cluster_tier": prof.get("cluster_tier"),
                "bottleneck_summary": "",
                "interventions": []
            })
        }

    mock_db = {
        "global": {
            "summary": summary,
            "countries": countries_list,
            "top_priority": top_priority
        },
        "countryDetails": country_details
    }

    mock_json = json.dumps(mock_db, ensure_ascii=False)

    js_template = """/**
 * EduCycle Real Dataset & Fallback Store (All 204 Dataset Countries)
 * Generated from processed datasets: basic_edu_share, gender_edu_gap, learning_adjusted_years, out_of_school_children.
 */
const MOCK_DB = %MOCK_JSON%;

function runMockSimulation({ code, retention_boost_pct, reusable_materials_pct }) {
  const details = MOCK_DB.countryDetails[code] || MOCK_DB.countryDetails.IND || Object.values(MOCK_DB.countryDetails)[0];
  const p = details.profile;
  const r_boost = Math.max(0, Math.min(50, Number(retention_boost_pct) || 0));
  const m_reusable = Math.max(0, Math.min(100, Number(reusable_materials_pct) || 0));

  const eff_drop = p.primary_to_secondary_drop != null ? p.primary_to_secondary_drop : 15.0;
  const eff_sec = p.secondary_enrolment != null ? p.secondary_enrolment : 65.0;
  const eff_lays = p.lays != null ? p.lays : 7.8;
  const eff_oos = p.total_out_of_school != null ? p.total_out_of_school : 250000;

  const boost_fraction = r_boost / 100.0;
  const delta_drop = eff_drop * boost_fraction;
  const proj_drop = Math.max(0.0, eff_drop - delta_drop);
  const proj_sec = Math.round(Math.min(100.0, eff_sec + delta_drop) * 10) / 10;
  const students_retained = Math.round(eff_oos * boost_fraction);
  const proj_oos = Math.max(0.0, eff_oos - students_retained);

  const proj_lays = Math.round(Math.min(14.0, eff_lays + (delta_drop * 0.1915)) * 10) / 10;

  const norm_lays = Math.max(0, Math.min(1, (14.0 - proj_lays) / 14.0));
  const norm_drop = Math.max(0, Math.min(1, proj_drop / 100.0));
  const norm_oos = Math.max(0, Math.min(1, Math.log1p(proj_oos) / 20.0));
  const proj_erwi = Math.round(Math.max(0, Math.min(1, 0.40 * norm_lays + 0.35 * norm_drop + 0.25 * norm_oos)) * 1000) / 10;

  const material_waste_reduction_pct = (m_reusable === 0 && r_boost === 0)
    ? 0.0
    : Math.round(Math.min(100.0, 0.70 * m_reusable + 0.4333 * r_boost) * 10) / 10;

  const paper_saved_kg = (students_retained * 3.5) * (m_reusable / 100.0 + 0.25) + (eff_oos * 0.10) * 3.5 * (m_reusable / 100.0);
  const metric_tons_paper = paper_saved_kg / 1000.0;
  const metric_tons_co2 = (paper_saved_kg * 0.95) / 1000.0;

  const savings_note = (students_retained > 0 || m_reusable > 0)
    ? `By shifting ${m_reusable.toFixed(0)}% of secondary instructional kits to circular/reusable models and achieving a ${r_boost.toFixed(0)}% retention boost, ${p.entity} prevents stranding learning resources for ${students_retained.toLocaleString()} students. This saves an estimated ${Math.round(metric_tons_paper).toLocaleString()} metric tons of virgin paper and avoids ~${Math.round(metric_tons_co2).toLocaleString()} metric tons of CO2 emissions annually, directly advancing SDG 12.5 (waste prevention).`
    : "Baseline scenario: Zero circular materials or retention boost applied. Material waste and student attrition continue at current baseline rates.";

  return {
    code: p.code,
    entity: p.entity,
    baseline: {
      erwi_score: p.erwi_score,
      lays: p.lays,
      secondary_enrolment: p.secondary_enrolment,
      out_of_school: p.total_out_of_school
    },
    projected: {
      erwi_score: proj_erwi,
      lays: proj_lays,
      secondary_enrolment: proj_sec,
      students_retained: students_retained,
      material_waste_reduction_pct: material_waste_reduction_pct,
      co2_and_paper_savings_note: savings_note
    }
  };
}
if (typeof window !== "undefined") {
  window.runDatasetSimulation = runMockSimulation;
}
"""
    final_js = js_template.replace("%MOCK_JSON%", mock_json)
    out_file = os.path.join("frontend", "mock_data.js")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(final_js)

    print(f"Successfully wrote {out_file} with {len(countries_list)} countries!")

if __name__ == "__main__":
    generate()
