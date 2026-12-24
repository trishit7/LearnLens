import json
import os

path = "processed/countries_data.json"
size = os.path.getsize(path)
print(f"File size: {size / (1024*1024):.2f} MB ({size:,} bytes)")

with open(path, "r", encoding="utf-8") as f:
    d = json.load(f)

print("Top keys:", list(d.keys()))
profiles = d.get("country_profiles", {})
print(f"Country profiles count: {len(profiles)}")

sample_code = list(profiles.keys())[0]
print(f"Sample country ({sample_code}) keys:", list(profiles[sample_code].keys()))

# Check size of individual sections
for k in d.keys():
    chunk = json.dumps(d[k])
    print(f"Key '{k}': {len(chunk) / 1024:.1f} KB")

# Inside a profile, check sizes
sample_profile = profiles[sample_code]
for pk in sample_profile.keys():
    pchunk = json.dumps(sample_profile[pk])
    print(f"  Profile key '{pk}': {len(pchunk)} bytes")
