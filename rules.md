# EduCycle Backend Invariants
- NEVER modify, overwrite, or delete the 4 original CSV files. Read them as read-only and save all generated outputs into `./processed/` and `./sample_responses/`.
- LOCKED API CONTRACT: Never rename endpoints (`/api/global`, `/api/countries`, `/api/country/{code}`, `/api/simulate`) or JSON keys without explicit permission, as the frontend teammate depends on exact key names.
- JSON SAFETY: Always convert `NaN`, `inf`, and NumPy types to native Python types (`None`, `float`, `int`) before returning FastAPI responses.
- CORS: Always keep FastAPI `CORSMiddleware` enabled (`allow_origins=["*"]`) for local frontend integration.
- VERIFICATION: After changing `pipeline.py`, `simulator.py`, or `main.py`, always run a quick Python check confirming all 4 endpoints return HTTP 200 and valid JSON for `IND`, `NGA`, `AFG`, and `FIN`.