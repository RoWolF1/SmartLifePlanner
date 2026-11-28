from datetime import date
from pydantic import BaseModel, Field
import datetime as dt

class UserProfile(BaseModel):
    user_id: int
    age: int
    gender: str
    height: float
    weight: float
    activity_level: str
    goal: str
    bmi: float
    bmr: float
    tdee: float
    target_calories: int


class MealData(BaseModel):
    meal_id: int
    meal_name: str
    meal_type: str
    calories: int
    price: float = 0
    tag: str | None = None


class DailyRecord(BaseModel):
    date: str
    calories_consumed: float | None = None
    calories_burned: float | None = None
    water_consumed: float | None = None
    sleep_hours: float | None = None
    steps: int | None = None


class ChatHistory(BaseModel):
    sender: str
    message: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    profile: UserProfile

    meals: list[MealData] = Field(
        default_factory=list
    )

    history: list[DailyRecord] = Field(
        default_factory=list
    )

    conversation: list[ChatHistory] = Field(
        default_factory=list
    )


class ChatResponse(BaseModel):
    reply: str
    intent: str | None = None
    confidence: float | None = None

    recommended_meals: list[MealData] = Field(
        default_factory=list
    )

    model_version: str

class IntentRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000
    )


class IntentResponse(BaseModel):
    intent: str
    predicted_intent: str
    confidence: float
    scores: dict[str, float]
    model_version: str

class EntityRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=4000
    )


class EntityItem(BaseModel):

    text: str

    label: str

    start: int

    end: int


class FoodEntity(BaseModel):

    food_name: str

    quantity: float | None = None

    unit: str | None = None


class EntityResponse(BaseModel):

    message: str

    entities: list[EntityItem]

    foods: list[FoodEntity]

    times: list[str]

    goals: list[str]

    model_version: str


class AnalyzeResponse(BaseModel):

    message: str

    intent: IntentResponse

    extraction: EntityResponse


class EatenMeal(BaseModel):
    meal_id: int
    times_eaten: int = Field(ge=1)


class RecommendationRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    profile: UserProfile
    meal_type: str
    target_date: date
    consumed_calories: float = Field(ge=0)
    meals: list[MealData]

    eaten_meals: list[EatenMeal] = Field(
        default_factory=list
    )

    top_k: int = Field(default=3, ge=1, le=10)


class RecommendedMeal(MealData):
    score: float
    calorie_score: float
    preference_score: float
    relevance_score: float

class RecommendationResponse(BaseModel):
    goal: str
    meal_type: str
    target_date: date
    target_calories: int
    consumed_calories: float
    remaining_calories: float
    meal_budget: float
    recommendations: list[RecommendedMeal]
    model_version: str


class WeightHistoryRecord(BaseModel):
    date: date
    weight_kg: float = Field(gt=0, le=350)

    calories_consumed: float | None = Field(
        default=None,
        ge=0
    )

    steps: int | None = Field(
        default=None,
        ge=0
    )

    water_consumed: float | None = Field(
        default=None,
        ge=0
    )

    sleep_hours: float | None = Field(
        default=None,
        ge=0,
        le=24
    )

    calories_burned: float | None = Field(
        default=None,
        ge=0
    )


class PredictionRequest(BaseModel):
    history: list[WeightHistoryRecord] = Field(
        min_length=14,
        max_length=365
    )

    horizon_days: int = Field(default=7)
    demo_mode: bool = False


class PredictionResponse(BaseModel):
    current_weight: float
    predicted_weight: float
    predicted_change: float
    reference_date: date
    prediction_date: date
    horizon_days: int
    trend: str
    model_name: str
    model_version: str
    is_demo: bool
    test_mae: float
    warning: str


class LifestyleRecord(BaseModel):
    date: dt.date

    calories_consumed: float | None = Field(
        default=None,
        ge=0
    )

    steps: int | None = Field(
        default=None,
        ge=0
    )

    water_ml: float | None = Field(
        default=None,
        ge=0
    )

    sleep_hours: float | None = Field(
        default=None,
        ge=0,
        le=24
    )

    activity_minutes: float | None = Field(
        default=None,
        ge=0,
        le=1440
    )


class MiningRequest(BaseModel):
    history: list[LifestyleRecord] = Field(
        min_length=14,
        max_length=365
    )

    demo_mode: bool = False


class ClusterDistribution(BaseModel):
    cluster_id: int
    days: int
    percentage: float


class ClusterProfile(BaseModel):
    cluster_id: int
    train_records: int
    averages: dict[str, float]


class MiningTrend(BaseModel):
    feature: str
    previous_average: float
    recent_average: float
    change: float
    change_percent: float | None = None


class DailyCluster(BaseModel):
    date: dt.date
    cluster_id: int
    distance: float


class MiningResponse(BaseModel):
    total_records: int
    analyzed_days: int
    excluded_days: int

    dominant_cluster: int
    latest_cluster: int

    cluster_distribution: list[ClusterDistribution]

    cluster_profile: ClusterProfile

    user_averages: dict[str, float]

    trends: list[MiningTrend]

    daily_clusters: list[DailyCluster]

    model_version: str
    is_demo: bool
    warning: str