"""NIBO demo policy and frozen historical research prediction API."""
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.api import Day, User, require_visible, router as api_router
from app.schemas import PredictionResponse, WearableFeatures
from app.services import logic, simulator, store

app = FastAPI(title="NIBO Research Predictions & Demo Policy")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": "NIBO demo policy and frozen research prediction API is running",
        "prediction_mode": "explicit_approved_historical_context",
        "model_availability": "see_each_task_response",
        "readiness_source": "demo_rule",
    }


@app.get("/api/v1/mock-prediction", response_model=PredictionResponse)
def get_mock_prediction(day: Day = store.DEFAULT_DAY):
    """Public synthetic demo; it never selects an approved historical record."""
    return logic.predict("DEMO-MOCK", simulator.generate("normal", seed=1), "normal", day,
                         include_models=False)


@app.get("/api/v1/predict/{astronaut_id}", response_model=PredictionResponse)
def predict(
    astronaut_id: str,
    user: User,
    scenario: str = Query("normal", pattern="^(normal|sleep_deprived|chaotic_schedule)$"),
    day: Day = store.DEFAULT_DAY,
):
    """Frozen tasks use only the explicitly mapped, authorized history context."""
    require_visible(user, astronaut_id)
    features = simulator.generate_for_user(astronaut_id, scenario, day)
    return logic.predict(astronaut_id, features, scenario, day)


@app.post("/api/v1/predict/{astronaut_id}", response_model=PredictionResponse, deprecated=True)
def predict_from_features(astronaut_id: str, features: WearableFeatures, user: User,
                          day: Day = store.DEFAULT_DAY):
    """Legacy manual demo inputs cannot substitute for approved ML history.

    Use GET on this route with an authorized mapped context for frozen results.
    This what-if response retains explicit unavailable task statuses.
    """
    require_visible(user, astronaut_id)
    return logic.predict(astronaut_id, features, "custom", day,
                         include_models=False, demo_input_source="manual_demo")


app.include_router(api_router)
