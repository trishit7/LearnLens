"""
EduCycle Data Engineering & Machine Learning Pipeline
Analyzes 4 global education datasets for UN SDG 12 (Responsible Consumption and Production).
Produces processed datasets, ML clusters, forecasts, and sample responses.
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional, Tuple

import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("EduCyclePipeline")

from config import settings

DATA_DIR = settings.DATA_DIR
PROCESSED_DIR = settings.PROCESSED_DIR
SAMPLE_RESPONSES_DIR = settings.SAMPLE_RESPONSES_DIR

os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(SAMPLE_RESPONSES_DIR, exist_ok=True)


def find_csv_file(filename: str) -> str:
    """Find CSV file either in ./data/ or project root without modifying it."""
    candidate_data = os.path.join(DATA_DIR, filename)
    if os.path.exists(candidate_data):
        return candidate_data
    candidate_root = os.path.join(os.path.dirname(__file__), filename)
    if os.path.exists(candidate_root):
        return candidate_root
    raise FileNotFoundError(f"Dataset {filename} not found in ./data/ or project root.")


def load_csv_safely(filename: str) -> pd.DataFrame:
    """Safely load CSV handling UTF-8 and latin-1 encodings and whitespace."""
    filepath = find_csv_file(filename)
    try:
        df = pd.read_csv(filepath, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(filepath, encoding="latin1")

    # Strip whitespace from column headers
    df.columns = df.columns.str.strip()

    # Filter to valid 3-letter ISO country codes
    if "Code" in df.columns:
        df = df[df["Code"].notna()]
        df["Code"] = df["Code"].astype(str).str.strip()
        df = df[(df["Code"].str.len() == 3) & (~df["Code"].str.startswith("OWID"))]

    return df


def clean_for_json(obj: Any) -> Any:
    """Ensure no NaN, Infinity, or non-serializable NumPy types enter JSON responses."""
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(v) for v in obj]
    elif isinstance(obj, (np.integer, int)):
        return int(obj)
    elif isinstance(obj, (np.floating, float)):
        if np.isnan(obj) or np.isinf(obj):
            return None
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return clean_for_json(obj.tolist())
    elif isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    elif obj is None or pd.isna(obj):
        return None
    return obj


def get_sdg12_interventions_catalog() -> Dict[str, List[Dict[str, Any]]]:
    """Structured list of 3 concrete SDG 12 Interventions per tier."""
    return {
        "Retention Cliff": [
            {
                "title": "Circular Textbook & Modular Kit Libraries",
                "description": "Deploy institutional multi-year book banks and durable STEM kits for transitioning primary-to-secondary students, replacing single-use print cycles.",
                "target_impact": "Saves $42/student annually and reduces secondary transition dropout by 18-24%.",
                "material_strategy": "Durable binding, closed-loop return deposits, and regional refurbishing hubs.",
                "sdg12_benefit": "Cuts single-use print textbook waste by 35-50% and reduces paper consumption.",
                "priority": "High"
            },
            {
                "title": "Secondary Transition Resource Vouchers",
                "description": "Incentivize lower secondary progression with reusable learning packs and uniform recycling exchanges across primary feeder schools.",
                "target_impact": "Reduces primary-to-secondary transition drop-off by up to 28% in vulnerable districts.",
                "material_strategy": "Modular uniform swapping and digital open educational resources (OER) on low-power devices.",
                "sdg12_benefit": "Prevents classroom material abandonment when students drop out before completing grades 6-9.",
                "priority": "High"
            },
            {
                "title": "Community Shared Learning Labs",
                "description": "Establish centralized science and vocational resource hubs shared across clusters of 5-10 secondary schools instead of duplicative equipping.",
                "target_impact": "Increases secondary practical science access by 65% at 30% of standard capital expenditure.",
                "material_strategy": "Shared mobile equipment libraries with serialized asset tracking and preventive maintenance.",
                "sdg12_benefit": "Reduces duplicate lab equipment purchasing by 60% and minimizes e-waste generation.",
                "priority": "Medium"
            }
        ],
        "Access Deficit": [
            {
                "title": "Mobile Solar Micro-School Kits",
                "description": "Deploy ruggedized, energy-independent mobile classroom units equipped with solar power and off-grid interactive displays to unreached rural zones.",
                "target_impact": "Brings foundational literacy and numeracy to 150-250 out-of-school children per mobile kit.",
                "material_strategy": "Modular recycled plastic chassis, ultra-low power hardware, and zero single-use consumables.",
                "sdg12_benefit": "Avoids brick-and-mortar infrastructure construction material footprint in remote areas.",
                "priority": "High"
            },
            {
                "title": "Gender-Equitable Reusable School Supply Hubs",
                "description": "Provide dedicated hygiene, safe transit materials, and reusable school essentials targeted at bringing out-of-school girls into classrooms.",
                "target_impact": "Reduces female out-of-school rate by up to 22% in critical access zones.",
                "material_strategy": "Locally produced washable and biodegradable materials using regional supply chains.",
                "sdg12_benefit": "Eliminates disposable packaging and supports localized circular manufacturing.",
                "priority": "High"
            },
            {
                "title": "Open-Access Radio & Low-Bandwidth Digital Curricula",
                "description": "Broadcast curriculum-aligned educational programming via solar radios and community transmitters paired with durable reusable workbooks.",
                "target_impact": "Expands educational coverage to 80% of out-of-school youth outside existing school grids.",
                "material_strategy": "Solar-rechargeable radios, flash-memory local nodes, and tear-resistant synthetic paper.",
                "sdg12_benefit": "Reduces physical textbook distribution logistics by 75% and curtails transport emissions.",
                "priority": "Medium"
            }
        ],
        "Quality Deficit": [
            {
                "title": "Teacher Pedagogy Toolkits & Structured Lesson Plans",
                "description": "Replace repetitive single-use workbooks with standardized scripted lesson modules that convert classroom seated time into actual foundational literacy.",
                "target_impact": "Boosts Learning-Adjusted Years of School (LAYS) by 1.2 to 1.8 years over 3-year cycles.",
                "material_strategy": "Modular binder systems where only updated pedagogical modules are printed rather than replacing whole books.",
                "sdg12_benefit": "Reduces annual curriculum reprint paper waste by 55% across primary and secondary schools.",
                "priority": "High"
            },
            {
                "title": "Formative Assessment & Adaptive Learning Kits",
                "description": "Implement reusable diagnostic learning mats and peer-tutoring activity slates to track reading and math proficiency continuously.",
                "target_impact": "Prevents the hidden failure where enrolled students spend years in class without achieving basic literacy.",
                "material_strategy": "Dry-erase laminated diagnostic mats and durable tactile math manipulatives.",
                "sdg12_benefit": "Replaces hundreds of thousands of single-use printed test booklets per district yearly.",
                "priority": "High"
            },
            {
                "title": "Curriculum Life-Cycle Optimization & Rationalization",
                "description": "Align syllabus revisions to 5-year cycles with digital errata addenda rather than initiating full national textbook reprints for minor changes.",
                "target_impact": "Saves national educational ministries 20-30% of their annual instructional procurement budget.",
                "material_strategy": "Standardized book specs, digital companion portals, and standardized paper weights.",
                "sdg12_benefit": "Halts premature pulping and destruction of obsolete textbook inventories.",
                "priority": "Medium"
            }
        ],
        "Benchmark Leader": [
            {
                "title": "100% Circular Procurement Standards for Educational Supply",
                "description": "Mandate cradle-to-cradle certification for all school furniture, digital hardware, and learning materials across public tenders.",
                "target_impact": "Diverts 95% of public educational procurement waste away from landfills.",
                "material_strategy": "Take-back agreements with suppliers, recycled post-consumer plastics, and certified sustainable timber.",
                "sdg12_benefit": "Establishes a global benchmark for zero-waste institutional schooling (SDG 12.7).",
                "priority": "High"
            },
            {
                "title": "Student-Led Material Circularity & E-Waste Labs",
                "description": "Integrate hands-on refurbishment and repair labs into secondary curriculum where students repair laptops and school apparatus.",
                "target_impact": "Extends school IT hardware lifecycle from 3 to 6+ years while teaching practical sustainability skills.",
                "material_strategy": "Right-to-repair modular computing kits and standardized replacement component banks.",
                "sdg12_benefit": "Reduces institutional e-waste by 60% and reinforces responsible consumption behaviors.",
                "priority": "Medium"
            },
            {
                "title": "Cross-Border Resource Sharing & OER Knowledge Exchange",
                "description": "Export open-source high-quality curricular frameworks and digital open education assets to peer nations experiencing quality deficits.",
                "target_impact": "Multiplies global impact of validated learning assets without material production costs.",
                "material_strategy": "100% digital CC-BY licensed content, zero physical shipping footprint.",
                "sdg12_benefit": "Maximizes human knowledge consumption efficiency while zeroing out resource extraction.",
                "priority": "Low"
            }
        ]
    }


def generate_bottleneck_summary(
    entity: str,
    tier: str,
    drop: Optional[float],
    lays: Optional[float],
    oos: Optional[float],
    sec_enrol: Optional[float],
    gap: Optional[float]
) -> str:
    """Generate concise 1-2 sentence data-backed explanation of country's exact gap."""
    drop_str = f"{drop:.1f}%" if drop is not None else "elevated"
    lays_str = f"{lays:.1f}" if lays is not None else "limited"
    oos_str = f"{int(oos):,}" if oos is not None else "a significant number of"
    sec_str = f"{sec_enrol:.1f}%" if sec_enrol is not None else "moderate"
    gap_str = f"{gap:.1f}%" if gap is not None else "notable"

    if tier == "Retention Cliff":
        return (
            f"{entity} experiences a critical retention cliff with a {drop_str} drop between primary and secondary schooling. "
            f"While foundational primary access is largely established, educational resources are stranded when students discontinue before secondary completion."
        )
    elif tier == "Access Deficit":
        return (
            f"{entity} contends with severe structural access barriers, leaving {oos_str} youth out of school alongside a secondary gender gap of {gap_str}. "
            f"Material and physical schooling investments struggle to penetrate marginalized rural and vulnerable communities."
        )
    elif tier == "Quality Deficit":
        return (
            f"Despite achieving {sec_str} secondary enrolment, {entity} yields only {lays_str} Learning-Adjusted Years of School (LAYS). "
            f"Physical classroom investments are underutilized due to low instructional efficiency and learning outcome dilution."
        )
    else:  # Benchmark Leader
        return (
            f"{entity} demonstrates high educational productivity with {lays_str} LAYS and low secondary attrition ({drop_str}). "
            f"Its strategic SDG 12 focus centers on leading cradle-to-cradle zero-waste procurement and institutional hardware circularity."
        )


def forecast_series(
    df_history: pd.DataFrame,
    val_col: str,
    is_percentage: bool = True
) -> List[Dict[str, Any]]:
    """
    Fits Ridge regression on historical data (>= 2000 where >= 3 data points exist)
    and forecasts next 5 years beyond latest reported year.
    Clamps enrolment to [0, 100] and out-of-school to >= 0.
    """
    df_clean = df_history.dropna(subset=["Year", val_col]).sort_values("Year")
    if len(df_clean) == 0:
        return []

    # Priority 1: recent years >= 2000 with >= 3 data points
    df_2000 = df_clean[df_clean["Year"] >= 2000]
    if len(df_2000) >= 3:
        train_df = df_2000
    elif len(df_clean) >= 3:
        # Fallback to most recent >= 3 points across all years
        train_df = df_clean.tail(10)
    elif len(df_clean) == 2:
        train_df = df_clean
    else:
        # Only 1 data point: project flat
        latest_yr = int(df_clean["Year"].iloc[-1])
        latest_val = float(df_clean[val_col].iloc[-1])
        res = []
        for i in range(1, 6):
            pred = round(latest_val, 1) if is_percentage else int(round(latest_val))
            res.append({"year": latest_yr + i, "predicted": pred})
        return res

    X = train_df[["Year"]].values
    y = train_df[val_col].values

    from sklearn.linear_model import Ridge
    model = Ridge(alpha=1.0)
    model.fit(X, y)

    latest_year = int(train_df["Year"].iloc[-1])
    future_years = np.array([[latest_year + i] for i in range(1, 6)])
    preds = model.predict(future_years)

    results = []
    for yr, pred in zip(future_years.flatten(), preds):
        if is_percentage:
            val = round(float(np.clip(pred, 0.0, 100.0)), 1)
        else:
            val = int(round(float(max(0.0, pred))))
        results.append({"year": int(yr), "predicted": val})

    return results


class EduCyclePipeline:
    def __init__(self):
        self.df_basic: Optional[pd.DataFrame] = None
        self.df_gap: Optional[pd.DataFrame] = None
        self.df_lays: Optional[pd.DataFrame] = None
        self.df_oos: Optional[pd.DataFrame] = None

        self.snapshot_df: Optional[pd.DataFrame] = None
        self.global_summary: Dict[str, Any] = {}
        self.countries_list: List[Dict[str, str]] = []
        self.country_profiles: Dict[str, Dict[str, Any]] = {}
        self.history_records: Dict[str, Dict[str, Any]] = {}
        self.forecast_records: Dict[str, Dict[str, Any]] = {}
        self.sdg12_records: Dict[str, Dict[str, Any]] = {}

        # Scaler artifacts for live simulation
        from sklearn.preprocessing import MinMaxScaler
        self.scaler_lays = MinMaxScaler()
        self.scaler_drop = MinMaxScaler()
        self.scaler_oos = MinMaxScaler()
        self.max_lays_val: float = 14.0
        self.medians: Dict[str, float] = {}

    def load_data(self) -> None:
        """Load 4 input CSV files."""
        logger.info("Loading input datasets...")
        self.df_basic = load_csv_safely("basic_edu_share.csv")
        self.df_gap = load_csv_safely("gender_edu_gap.csv")
        self.df_lays = load_csv_safely("learning_adjusted_years.csv")
        self.df_oos = load_csv_safely("out_of_school_children.csv")
        logger.info(
            f"Loaded datasets: basic={len(self.df_basic)}, gap={len(self.df_gap)}, "
            f"lays={len(self.df_lays)}, oos={len(self.df_oos)}"
        )

    def build_snapshot_table(self) -> pd.DataFrame:
        """
        Build Country Snapshot Table by taking latest non-null value per country
        (Year >= 2010) for each metric independently, then merging on Code and Entity.
        """
        logger.info("Building country snapshot table (Year >= 2010 latest values)...")

        # Collect unique valid country codes and entities
        entity_map: Dict[str, str] = {}
        for df in [self.df_basic, self.df_gap, self.df_lays, self.df_oos]:
            for _, row in df[["Code", "Entity"]].drop_duplicates("Code").iterrows():
                entity_map[row["Code"]] = row["Entity"]

        metric_definitions = {
            "no_formal_edu_share": (self.df_basic, "Share of population with no formal education, 1820-2020"),
            "some_formal_edu_share": (self.df_basic, "Share of population with some formal education, 1820-2020"),
            "tertiary_female": (self.df_gap, "Combined gross enrolment ratio for tertiary education, female"),
            "tertiary_male": (self.df_gap, "Combined gross enrolment ratio for tertiary education, male"),
            "secondary_male": (self.df_gap, "Combined total net enrolment rate, secondary, male"),
            "secondary_female": (self.df_gap, "Combined total net enrolment rate, secondary, female"),
            "primary_female": (self.df_gap, "Combined total net enrolment rate, primary, female"),
            "primary_male": (self.df_gap, "Combined total net enrolment rate, primary, male"),
            "lays": (self.df_lays, "Learning-Adjusted Years of School"),
            "oos_male": (self.df_oos, "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)"),
            "oos_female": (self.df_oos, "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)"),
        }

        # Initialize base table
        data_by_code: Dict[str, Dict[str, Any]] = {
            code: {"Code": code, "Entity": entity} for code, entity in entity_map.items()
        }

        for metric_name, (df, col_name) in metric_definitions.items():
            valid_rows = df[(df["Year"] >= 2010) & df[col_name].notna()].sort_values("Year")
            latest_per_country = valid_rows.groupby("Code").last().reset_index()
            for _, row in latest_per_country.iterrows():
                c = row["Code"]
                if c in data_by_code:
                    data_by_code[c][metric_name] = row[col_name]

        snap_df = pd.DataFrame(list(data_by_code.values()))

        # Filter out entities that have no data at all in Year >= 2010 across all metrics
        metric_cols = list(metric_definitions.keys())
        snap_df = snap_df[snap_df[metric_cols].notna().any(axis=1)].copy()

        # Compute derived features
        snap_df["primary_enrolment_avg"] = snap_df[["primary_male", "primary_female"]].mean(axis=1)
        snap_df["secondary_enrolment_avg"] = snap_df[["secondary_male", "secondary_female"]].mean(axis=1)
        
        # Primary to secondary drop = max(0, primary - secondary)
        snap_df["primary_to_secondary_drop"] = (
            snap_df["primary_enrolment_avg"] - snap_df["secondary_enrolment_avg"]
        ).clip(lower=0)

        # Gender parity gap secondary = abs(secondary_male - secondary_female)
        snap_df["gender_parity_gap_secondary"] = (
            snap_df["secondary_male"] - snap_df["secondary_female"]
        ).abs()

        # Total out of school = oos_male + oos_female
        snap_df["total_out_of_school"] = snap_df["oos_male"] + snap_df["oos_female"]

        # Female out of school share = oos_female / total_out_of_school * 100
        snap_df["female_out_of_school_share"] = np.where(
            snap_df["total_out_of_school"] > 0,
            (snap_df["oos_female"] / snap_df["total_out_of_school"]) * 100.0,
            np.nan
        )

        # Flag original nulls clearly
        snap_df["lays_is_imputed"] = snap_df["lays"].isna()
        snap_df["drop_is_imputed"] = snap_df["primary_to_secondary_drop"].isna()
        snap_df["oos_is_imputed"] = snap_df["total_out_of_school"].isna()
        snap_df["gender_gap_is_imputed"] = snap_df["gender_parity_gap_secondary"].isna()
        snap_df["secondary_is_imputed"] = snap_df["secondary_enrolment_avg"].isna()
        snap_df["primary_is_imputed"] = snap_df["primary_enrolment_avg"].isna()

        return snap_df

    def run_ml_and_scoring(self, snap_df: pd.DataFrame) -> pd.DataFrame:
        """
        Imputes missing values with median ONLY for ML/ERWI scoring,
        calculates ERWI, fits KMeans(n_clusters=4, random_state=42),
        dynamically labels clusters into 4 SDG 12 tiers, and assigns risk levels.
        """
        logger.info("Computing ERWI scores and performing K-Means clustering...")
        from sklearn.preprocessing import MinMaxScaler, StandardScaler
        from sklearn.cluster import KMeans

        imputed_df = snap_df.copy()
        numeric_features = [
            "lays",
            "primary_to_secondary_drop",
            "total_out_of_school",
            "gender_parity_gap_secondary",
            "primary_enrolment_avg",
            "secondary_enrolment_avg"
        ]

        # Calculate medians for ML/ERWI scoring and live simulator usage
        for col in numeric_features:
            median_val = float(snap_df[col].dropna().median())
            self.medians[col] = median_val
            imputed_df[col] = imputed_df[col].fillna(median_val)

        # 1. ERWI Calculation
        self.max_lays_val = float(imputed_df["lays"].max())
        lays_diff = (self.max_lays_val - imputed_df["lays"]).values.reshape(-1, 1)
        lays_deficit = self.scaler_lays.fit_transform(lays_diff).flatten()

        drop_vals = imputed_df["primary_to_secondary_drop"].values.reshape(-1, 1)
        drop_norm = self.scaler_drop.fit_transform(drop_vals).flatten()

        imputed_df["log_oos"] = np.log1p(imputed_df["total_out_of_school"])
        oos_vals = imputed_df["log_oos"].values.reshape(-1, 1)
        oos_norm = self.scaler_oos.fit_transform(oos_vals).flatten()

        erwi_raw = (0.40 * lays_deficit + 0.35 * drop_norm + 0.25 * oos_norm) * 100.0
        snap_df["erwi_score"] = np.round(erwi_raw, 1)

        # 2. KMeans Clustering on standardized features
        cluster_features = ["lays", "primary_to_secondary_drop", "log_oos", "gender_parity_gap_secondary"]
        scaler = StandardScaler()
        X = scaler.fit_transform(imputed_df[cluster_features])

        kmeans = KMeans(n_clusters=4, random_state=42)
        imputed_df["cluster_id"] = kmeans.fit_predict(X)

        # Centroid characteristics analysis
        centroids = pd.DataFrame(
            scaler.inverse_transform(kmeans.cluster_centers_),
            columns=cluster_features
        )
        centroids["cluster_id"] = range(4)

        # Dynamically assign tier labels based on centroid characteristics:
        # - "Benchmark Leader": highest LAYS (and lowest drop)
        # - "Retention Cliff": highest primary_to_secondary_drop
        # - "Access Deficit": higher gender parity gap / access exclusion
        # - "Quality Deficit": decent enrolment but lower LAYS
        tier_mapping: Dict[int, str] = {}
        remaining_ids = set(range(4))

        # 1. Benchmark Leader -> highest LAYS
        leader_id = int(centroids.loc[centroids["lays"].idxmax(), "cluster_id"])
        tier_mapping[leader_id] = "Benchmark Leader"
        remaining_ids.remove(leader_id)

        # 2. Retention Cliff -> highest drop among remaining
        rem_df = centroids[centroids["cluster_id"].isin(remaining_ids)]
        cliff_id = int(rem_df.loc[rem_df["primary_to_secondary_drop"].idxmax(), "cluster_id"])
        tier_mapping[cliff_id] = "Retention Cliff"
        remaining_ids.remove(cliff_id)

        # 3. Access Deficit vs Quality Deficit
        last_two = list(remaining_ids)
        c_a, c_b = last_two[0], last_two[1]
        row_a = centroids[centroids["cluster_id"] == c_a].iloc[0]
        row_b = centroids[centroids["cluster_id"] == c_b].iloc[0]

        # Cluster with higher gender disparity / access barrier -> Access Deficit
        if row_a["gender_parity_gap_secondary"] >= row_b["gender_parity_gap_secondary"]:
            tier_mapping[c_a] = "Access Deficit"
            tier_mapping[c_b] = "Quality Deficit"
        else:
            tier_mapping[c_b] = "Access Deficit"
            tier_mapping[c_a] = "Quality Deficit"

        logger.info(f"Dynamic Cluster Tier Mapping: {tier_mapping}")

        imputed_df["cluster_tier"] = imputed_df["cluster_id"].map(tier_mapping)
        snap_df["cluster_tier"] = imputed_df["cluster_tier"]

        # Risk level: High (>=60), Medium (35-59.9), Low (<35)
        snap_df["risk_level"] = np.where(
            snap_df["erwi_score"] >= 60.0,
            "High",
            np.where(snap_df["erwi_score"] >= 35.0, "Medium", "Low")
        )

        return snap_df

    def generate_histories_and_forecasts(self) -> None:
        """
        Precompute historical trends and 5-year forecasts for all countries.
        """
        logger.info("Computing historical series and 5-year Ridge forecasts...")
        codes = self.snapshot_df["Code"].tolist()

        interventions_catalog = get_sdg12_interventions_catalog()

        for code in codes:
            row = self.snapshot_df[self.snapshot_df["Code"] == code].iloc[0]
            entity = row["Entity"]
            tier = row["cluster_tier"]

            # 1. Historical Basic Education
            sub_basic = self.df_basic[self.df_basic["Code"] == code].sort_values("Year")
            col_no_edu = "Share of population with no formal education, 1820-2020"
            col_some_edu = "Share of population with some formal education, 1820-2020"
            basic_edu_history = []
            for _, r in sub_basic.iterrows():
                with_val = r[col_some_edu] if pd.notna(r[col_some_edu]) else None
                no_val = r[col_no_edu] if pd.notna(r[col_no_edu]) else None
                if with_val is not None or no_val is not None:
                    basic_edu_history.append({
                        "year": int(r["Year"]),
                        "with_edu": round(float(with_val), 1) if with_val is not None else None,
                        "no_edu": round(float(no_val), 1) if no_val is not None else None,
                    })

            # 2. Historical Enrolment
            sub_gap = self.df_gap[self.df_gap["Code"] == code].sort_values("Year")
            enrolment_history = []
            for _, r in sub_gap.iterrows():
                pm = r["Combined total net enrolment rate, primary, male"]
                pf = r["Combined total net enrolment rate, primary, female"]
                sm = r["Combined total net enrolment rate, secondary, male"]
                sf = r["Combined total net enrolment rate, secondary, female"]
                if any(pd.notna(x) for x in [pm, pf, sm, sf]):
                    enrolment_history.append({
                        "year": int(r["Year"]),
                        "primary_male": round(float(pm), 1) if pd.notna(pm) else None,
                        "primary_female": round(float(pf), 1) if pd.notna(pf) else None,
                        "secondary_male": round(float(sm), 1) if pd.notna(sm) else None,
                        "secondary_female": round(float(sf), 1) if pd.notna(sf) else None,
                    })

            # 3. Historical Out of School
            sub_oos = self.df_oos[self.df_oos["Code"] == code].sort_values("Year")
            col_oos_m = "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)"
            col_oos_f = "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)"
            oos_history = []
            for _, r in sub_oos.iterrows():
                m_val = r[col_oos_m]
                f_val = r[col_oos_f]
                tot = (m_val if pd.notna(m_val) else 0) + (f_val if pd.notna(f_val) else 0)
                if pd.notna(m_val) or pd.notna(f_val):
                    oos_history.append({
                        "year": int(r["Year"]),
                        "male": int(round(m_val)) if pd.notna(m_val) else None,
                        "female": int(round(f_val)) if pd.notna(f_val) else None,
                        "total": int(round(tot)) if pd.notna(tot) else None,
                    })

            # 4. Historical LAYS
            sub_lays = self.df_lays[self.df_lays["Code"] == code].sort_values("Year")
            lays_history = []
            for _, r in sub_lays.iterrows():
                l_val = r["Learning-Adjusted Years of School"]
                if pd.notna(l_val):
                    lays_history.append({
                        "year": int(r["Year"]),
                        "value": round(float(l_val), 1)
                    })

            self.history_records[code] = {
                "basic_edu": basic_edu_history,
                "enrolment": enrolment_history,
                "out_of_school": oos_history,
                "lays": lays_history,
            }

            # 5. Forecasts
            # Secondary enrolment series
            sub_gap_copy = sub_gap.copy()
            sub_gap_copy["sec_avg"] = sub_gap_copy[
                ["Combined total net enrolment rate, secondary, male", "Combined total net enrolment rate, secondary, female"]
            ].mean(axis=1)
            forecast_sec = forecast_series(sub_gap_copy[["Year", "sec_avg"]], "sec_avg", is_percentage=True)

            # Out of school series
            sub_oos_copy = sub_oos.copy()
            sub_oos_copy["tot_oos"] = sub_oos_copy[col_oos_m] + sub_oos_copy[col_oos_f]
            forecast_oos = forecast_series(sub_oos_copy[["Year", "tot_oos"]], "tot_oos", is_percentage=False)

            self.forecast_records[code] = {
                "secondary_enrolment": forecast_sec,
                "out_of_school": forecast_oos
            }

            # 6. SDG 12 Plan
            drop_v = row["primary_to_secondary_drop"] if pd.notna(row["primary_to_secondary_drop"]) else None
            lays_v = row["lays"] if pd.notna(row["lays"]) else None
            oos_v = row["total_out_of_school"] if pd.notna(row["total_out_of_school"]) else None
            sec_v = row["secondary_enrolment_avg"] if pd.notna(row["secondary_enrolment_avg"]) else None
            gap_v = row["gender_parity_gap_secondary"] if pd.notna(row["gender_parity_gap_secondary"]) else None

            bottleneck_text = generate_bottleneck_summary(
                entity=entity,
                tier=tier,
                drop=drop_v,
                lays=lays_v,
                oos=oos_v,
                sec_enrol=sec_v,
                gap=gap_v
            )

            self.sdg12_records[code] = {
                "cluster_tier": tier,
                "bottleneck_summary": bottleneck_text,
                "interventions": interventions_catalog[tier]
            }

    def prepare_api_structures(self) -> None:
        """Prepare global summary, country summaries, and full country profiles."""
        logger.info("Assembling API data structures...")
        total_countries = len(self.snapshot_df)
        avg_erwi = round(float(self.snapshot_df["erwi_score"].mean()), 1)
        avg_lays = round(float(self.snapshot_df["lays"].dropna().mean()), 1)
        total_oos = int(self.snapshot_df["total_out_of_school"].dropna().sum())
        high_risk_count = int((self.snapshot_df["risk_level"] == "High").sum())

        self.global_summary = {
            "total_countries": total_countries,
            "avg_erwi": avg_erwi,
            "avg_lays": avg_lays,
            "total_out_of_school": total_oos,
            "high_risk_countries_count": high_risk_count
        }

        # Build list of country summaries
        country_summaries: List[Dict[str, Any]] = []
        for _, row in self.snapshot_df.iterrows():
            c_dict = {
                "code": str(row["Code"]),
                "entity": str(row["Entity"]),
                "erwi_score": round(float(row["erwi_score"]), 1),
                "lays": round(float(row["lays"]), 1) if pd.notna(row["lays"]) else None,
                "primary_enrolment": round(float(row["primary_enrolment_avg"]), 1) if pd.notna(row["primary_enrolment_avg"]) else None,
                "secondary_enrolment": round(float(row["secondary_enrolment_avg"]), 1) if pd.notna(row["secondary_enrolment_avg"]) else None,
                "primary_to_secondary_drop": round(float(row["primary_to_secondary_drop"]), 1) if pd.notna(row["primary_to_secondary_drop"]) else None,
                "total_out_of_school": int(round(row["total_out_of_school"])) if pd.notna(row["total_out_of_school"]) else None,
                "gender_parity_gap": round(float(row["gender_parity_gap_secondary"]), 1) if pd.notna(row["gender_parity_gap_secondary"]) else None,
                "cluster_tier": str(row["cluster_tier"]),
                "risk_level": str(row["risk_level"]),
            }
            country_summaries.append(c_dict)

            # Country profile includes basic_edu_share_pct and female_out_of_school_share
            profile = dict(c_dict)
            profile["basic_edu_share_pct"] = (
                round(float(row["some_formal_edu_share"]), 1)
                if pd.notna(row["some_formal_edu_share"]) else None
            )
            profile["female_out_of_school_share"] = (
                round(float(row["female_out_of_school_share"]), 1)
                if pd.notna(row["female_out_of_school_share"]) else None
            )
            profile["female_oos_share"] = profile["female_out_of_school_share"]
            self.country_profiles[row["Code"]] = profile

        # Top 10 priority countries sorted by erwi_score descending
        top_priority = sorted(country_summaries, key=lambda x: x["erwi_score"], reverse=True)[:10]

        self.global_response = {
            "summary": self.global_summary,
            "countries": country_summaries,
            "top_priority": top_priority
        }

        # Sorted countries list for GET /api/countries
        self.countries_list = sorted(
            [{"code": c["code"], "entity": c["entity"]} for c in country_summaries],
            key=lambda x: x["entity"].lower()
        )

    def export_artifacts(self) -> None:
        """
        Export processed snapshot CSV, complete JSON data store, and sample responses.
        """
        logger.info("Exporting processed data and sample response files...")

        # 1. snapshot.csv
        snapshot_csv_path = os.path.join(PROCESSED_DIR, "snapshot.csv")
        self.snapshot_df.to_csv(snapshot_csv_path, index=False)
        logger.info(f"Saved snapshot to {snapshot_csv_path}")

        # 2. Processed master data
        master_data = {
            "global_summary": self.global_summary,
            "countries_list": self.countries_list,
            "country_profiles": self.country_profiles,
            "history_records": self.history_records,
            "forecast_records": self.forecast_records,
            "sdg12_records": self.sdg12_records,
            "simulation_meta": {
                "max_lays": self.max_lays_val,
                "medians": self.medians,
                "scaler_lays_min": float(self.scaler_lays.data_min_[0]),
                "scaler_lays_max": float(self.scaler_lays.data_max_[0]),
                "scaler_drop_min": float(self.scaler_drop.data_min_[0]),
                "scaler_drop_max": float(self.scaler_drop.data_max_[0]),
                "scaler_oos_min": float(self.scaler_oos.data_min_[0]),
                "scaler_oos_max": float(self.scaler_oos.data_max_[0]),
            }
        }
        master_json_path = os.path.join(PROCESSED_DIR, "countries_data.json")
        with open(master_json_path, "w", encoding="utf-8") as f:
            json.dump(clean_for_json(master_data), f, indent=2)
        logger.info(f"Saved master data to {master_json_path}")

        # 3. Export Sample Responses for Frontend integration
        # a. sample_global.json
        with open(os.path.join(SAMPLE_RESPONSES_DIR, "sample_global.json"), "w", encoding="utf-8") as f:
            json.dump(clean_for_json(self.global_response), f, indent=2)

        # b. sample_countries.json
        with open(os.path.join(SAMPLE_RESPONSES_DIR, "sample_countries.json"), "w", encoding="utf-8") as f:
            json.dump(clean_for_json(self.countries_list), f, indent=2)

        # c. Sample country endpoints (IND, NGA, AFG, FIN)
        for code in ["IND", "NGA", "AFG", "FIN"]:
            if code in self.country_profiles:
                c_payload = {
                    "profile": self.country_profiles[code],
                    "history": self.history_records[code],
                    "forecast": self.forecast_records[code],
                    "sdg12_plan": self.sdg12_records[code],
                }
                sample_file = os.path.join(SAMPLE_RESPONSES_DIR, f"sample_country_{code}.json")
                with open(sample_file, "w", encoding="utf-8") as f:
                    json.dump(clean_for_json(c_payload), f, indent=2)

        # d. sample_simulate_IND.json
        from simulator import simulate_policy
        sample_sim = simulate_policy("IND", 15.0, 40.0, master_data)
        with open(os.path.join(SAMPLE_RESPONSES_DIR, "sample_simulate_IND.json"), "w", encoding="utf-8") as f:
            json.dump(clean_for_json(sample_sim), f, indent=2)

        logger.info("All artifacts and sample responses successfully exported!")

    def run(self) -> None:
        """Run full data pipeline end to end."""
        self.load_data()
        self.snapshot_df = self.build_snapshot_table()
        self.snapshot_df = self.run_ml_and_scoring(self.snapshot_df)
        self.generate_histories_and_forecasts()
        self.prepare_api_structures()
        self.export_artifacts()


if __name__ == "__main__":
    pipeline = EduCyclePipeline()
    pipeline.run()
    logger.info("Pipeline executed successfully!")
