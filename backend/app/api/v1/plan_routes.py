from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_jwt_token, resolve_token
from app.models.user import User
from app.models.transformation_plan import TransformationPlan
from app.models.timeline import Timeline
from app.models.dietary_plan import DietaryPlan
from app.agents.workout_agent import run_workout_agent
from app.agents.diet_agent import run_diet_agent
from app.agents.timeline_agent import run_timeline_agent

router = APIRouter(prefix="/plan", tags=["plan"])


def get_current_user_id(token: Optional[str], authorization: Optional[str]) -> int:
    jwt_token = resolve_token(token, authorization)
    user_id = verify_jwt_token(jwt_token) if jwt_token else None
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return int(user_id)


_WORKOUT_KEYS = ["primary_strategy", "agent_reasoning"]
_DIET_KEYS = [
    "tdee", "daily_calories", "caloric_strategy", "caloric_adjustment",
    "protein_g", "carbs_g", "fats_g", "meals_per_day", "meal_complexity",
    "water_intake_liters", "cheat_meals_per_week", "dietary_preference",
    "foods_to_avoid", "diet_reasoning",
]
_TIMELINE_KEYS = [
    "total_months_optimistic", "total_months_realistic", "total_months_conservative",
    "consistency_score", "consistency_impact",
    "phase_1_goal", "phase_1_months", "phase_2_goal", "phase_2_months",
    "phase_3_goal", "phase_3_months",
    "milestone_1_month", "milestone_1_description",
    "milestone_2_month", "milestone_2_description",
    "milestone_3_month", "milestone_3_description",
]


def _build_user_dict(user: User) -> dict:
    return {
        "user_id": user.id,
        "name": user.name,
        "age": user.age,
        "biological_sex": user.biological_sex,
        "height_cm": user.height_cm,
        "weight_kg": user.weight_kg,
        "experience_level": user.experience_level,
        "days_available": user.days_available,
        "skip_frequency": user.skip_frequency,
        "diet_strictness": user.diet_strictness,
        "dietary_preference": user.dietary_preference,
        "foods_to_avoid": user.foods_to_avoid,
        "meals_per_day": user.meals_per_day,
        "primary_goal": user.primary_goal,
        "sleep_hours": user.sleep_hours,
        "stress_level": user.stress_level,
        "job_activity": user.job_activity,
        "diet_quality": user.diet_quality,
        "consistency_score": user.consistency_score,
        "uses_supplements": user.uses_supplements,
        "session_duration": user.session_duration,
        "follows_progressive_overload": user.follows_progressive_overload,
    }


def build_profile_plan(user: User) -> tuple[TransformationPlan, DietaryPlan, Timeline]:
    """Generate planning suggestions independently of any uploaded photos."""
    profile = _build_user_dict(user)
    workout = run_workout_agent(profile)
    workout = {key: workout[key] for key in _WORKOUT_KEYS if key in workout}
    diet = run_diet_agent(profile, {})
    timeline = run_timeline_agent(profile, workout, diet)
    return (
        TransformationPlan(user_id=user.id, **workout),
        DietaryPlan(user_id=user.id, **{key: diet[key] for key in _DIET_KEYS if key in diet}),
        Timeline(user_id=user.id, **{key: timeline[key] for key in _TIMELINE_KEYS if key in timeline}),
    )


def _public_plan(record, keys):
    if record is None:
        return None
    return {key: getattr(record, key) for key in ("id", "user_id", "created_at", *keys)}


def plan_payload(workout, diet, timeline):
    return {
        "transformation_plan": _public_plan(workout, _WORKOUT_KEYS),
        "dietary_plan": _public_plan(diet, _DIET_KEYS),
        "timeline": _public_plan(timeline, _TIMELINE_KEYS),
        "plan_source": "profile_based_suggestions",
    }


@router.get("")
def get_plan(
    token: Optional[str] = None,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
):
    """Fetch current workout/diet/timeline plan."""
    user_id = get_current_user_id(token, authorization)

    transformation = db.query(TransformationPlan).filter(
        TransformationPlan.user_id == user_id
    ).order_by(TransformationPlan.created_at.desc(), TransformationPlan.id.desc()).first()

    timeline = db.query(Timeline).filter(
        Timeline.user_id == user_id
    ).order_by(Timeline.created_at.desc(), Timeline.id.desc()).first()

    diet = db.query(DietaryPlan).filter(
        DietaryPlan.user_id == user_id
    ).order_by(DietaryPlan.created_at.desc(), DietaryPlan.id.desc()).first()

    if not transformation and not timeline and not diet:
        raise HTTPException(status_code=404, detail="No plan found for this user")

    return {
        "user_id": user_id,
        **plan_payload(transformation, diet, timeline),
    }


@router.post("/regenerate")
def regenerate_plan(
    token: Optional[str] = None,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
):
    """Regenerate planning suggestions from the user profile."""
    user_id = get_current_user_id(token, authorization)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    transformation_plan, dietary_plan, timeline = build_profile_plan(user)
    db.add_all((transformation_plan, dietary_plan, timeline))
    db.commit()

    return {
        "message": "Plan regenerated successfully",
        "user_id": user_id,
        "transformation_plan_id": transformation_plan.id,
        "dietary_plan_id": dietary_plan.id,
        "timeline_id": timeline.id,
    }
