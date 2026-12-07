"""Development endpoint for inspecting the same CV report as the scan route."""

from fastapi import APIRouter, Form, UploadFile
from fastapi.responses import JSONResponse

from app.services.cv_service import CVService, ValidationError
from app.services.scan_images import read_pose_pair

router = APIRouter()


@router.post("/dev/test-cv", response_model=None)
def test_cv(
    front_image: UploadFile,
    back_image: UploadFile,
    front_pose_type: str = Form(...),
    back_pose_type: str = Form(...),
):
    try:
        images = read_pose_pair(front_image, back_image, front_pose_type, back_pose_type)
        return CVService().process_pair(*images)
    except ValidationError as error:
        return JSONResponse(
            status_code=503 if error.reason == "cv_dependency_error" else 422,
            content={"status": "rejected", "reason": error.reason, "message": str(error)},
        )
