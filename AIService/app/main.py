from pathlib import Path

from fastapi import FastAPI, HTTPException

from app.schemas import (
    IntentRequest,
    IntentResponse,
    EntityRequest,
    EntityResponse,
    AnalyzeResponse,
    RecommendationRequest,
    RecommendationResponse,
    PredictionRequest,
    PredictionResponse,
    MiningRequest,
    MiningResponse
)

from app.inference import predict_intent
from app.entity_extractor import extract_entities
from app.recommender import recommend_meals
from app.prediction import predict_weight
from app.clustering import mine_lifestyle


app = FastAPI(
    title="LifeSmart AI Service",
    description="SmartLifePlanner AI System",
    version="1.5.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "models"


# ==========================================
# ROOT
# ==========================================

@app.get("/")
def root():

    return {
        "service": "LifeSmart AI",
        "version": "1.5.0",
        "status": "running"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "running",

        "models": {
            "intent": (
                MODEL_DIR / "intent/model.joblib"
            ).exists(),

            "ner": (
                MODEL_DIR / "ner/config.cfg"
            ).exists(),

            "recommendation": (
                MODEL_DIR / "recommendation/model.joblib"
            ).exists(),

            "prediction": (
                MODEL_DIR / "prediction/model.joblib"
            ).exists(),

            "clustering": (
                MODEL_DIR / "clustering/model.joblib"
            ).exists()
        }
    }


# ==========================================
# INTENT CLASSIFICATION
# ==========================================

@app.post(
    "/ai/intent",
    response_model=IntentResponse,
    tags=["Intent Classification"]
)
def classify_intent(request: IntentRequest):

    try:

        return predict_intent(request.message)

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# ENTITY EXTRACTION
# ==========================================

@app.post(
    "/ai/entities",
    response_model=EntityResponse,
    tags=["Entity Extraction"]
)
def entities(request: EntityRequest):

    try:

        return extract_entities(request.message)

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# NLP ANALYSIS
# ==========================================

@app.post(
    "/ai/analyze",
    response_model=AnalyzeResponse,
    tags=["NLP Analysis"]
)
def analyze(request: EntityRequest):

    try:

        return {
            "message": request.message,

            "intent": predict_intent(
                request.message
            ),

            "extraction": extract_entities(
                request.message
            )
        }

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# MEAL RECOMMENDATION
# ==========================================

@app.post(
    "/ai/recommend",
    response_model=RecommendationResponse,
    tags=["Meal Recommendation"]
)
def recommend(request: RecommendationRequest):

    try:

        return recommend_meals(request)

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# WEIGHT PREDICTION
# ==========================================

@app.post(
    "/ai/predict",
    response_model=PredictionResponse,
    tags=["Prediction Model"]
)
def predict(request: PredictionRequest):

    try:

        return predict_weight(request)

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================================
# DATA MINING AND CLUSTERING
# ==========================================

@app.post(
    "/ai/mine",
    response_model=MiningResponse,
    tags=["Data Mining"]
)
def mine(request: MiningRequest):

    try:

        return mine_lifestyle(request)

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )