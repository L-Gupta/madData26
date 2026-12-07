import json

from app.agents.gemini_client import call_gemini, parse_json


def run_workout_agent(user: dict) -> dict:
    """Suggest a training strategy from the stated goal and profile."""
    prompt = f"""
Suggest a general fitness training strategy from the stated goal and preferences.
Profile: {json.dumps(user)}
Return a JSON object with primary_strategy (bulk, cut, or recomp) and
agent_reasoning (brief advice about the goal, schedule and training habits).
Avoid estimating physiology, body composition, or biological limits.
"""
    try:
        return parse_json(call_gemini(prompt))
    except Exception:
        strategy = {"build_muscle": "bulk", "lose_fat": "cut"}.get(user.get("primary_goal"), "recomp")
        return {
            "primary_strategy": strategy,
            "agent_reasoning": "Starting strategy based on the stated training goal.",
        }
