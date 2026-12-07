"""Run a two-view pose scan and keep its report separate from plan suggestions."""

from fastapi import APIRouter, Depends, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.v1.plan_routes import build_profile_plan, get_current_user_id, plan_payload
from app.core.database import get_db
from app.models.body_analysis import BodyAnalysis
from app.models.user import User
from app.services.cv_service import CVService, ValidationError
from app.services.scan_images import read_pose_pair

router = APIRouter(prefix="/predict", tags=["predict"])


def _scan_payload(analysis):
    return {
        "id": analysis.id,
        "user_id": analysis.user_id,
        "created_at": analysis.created_at,
        "pose_report": analysis.pose_report,
    }


@router.post("")
def upload_and_predict(
    front_image: UploadFile,
    back_image: UploadFile,
    front_pose_type: str = Form(...),
    back_pose_type: str = Form(...),
    token: str | None = Form(None),
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
):
    """Save projected ratios and generate a profile-based plan."""
    user_id = get_current_user_id(token, authorization)
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        images = read_pose_pair(front_image, back_image, front_pose_type, back_pose_type)
        pose_report = CVService().process_pair(*images)
    except ValidationError as error:
        return JSONResponse(
            status_code=503 if error.reason == "cv_dependency_error" else 422,
            content={"status": "rejected", "reason": error.reason, "message": str(error)},
        )

    analysis = BodyAnalysis(user_id=user_id, pose_report=pose_report)
    workout, diet, timeline = build_profile_plan(user)
    db.add_all((analysis, workout, diet, timeline))
    db.commit()
    return {
        "user_id": user_id,
        "body_analysis": _scan_payload(analysis),
        **plan_payload(workout, diet, timeline),
    }


@router.get("/{scan_id}")
def get_prediction(
    scan_id: int,
    token: str | None = None,
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
):
    """Retrieve the authenticated owner's scan without exposing legacy estimates."""
    user_id = get_current_user_id(token, authorization)
    analysis = db.query(BodyAnalysis).filter_by(id=scan_id, user_id=user_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Scan not found")
    return _scan_payload(analysis)
