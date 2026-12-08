"""Report photos: upload, view, delete (SRS FR-13, FR-14, FR-27, NFR-P03, NFR-SEC05)."""
from fastapi import APIRouter, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse

from ..config import settings
from ..deps import CurrentUser, DbSession
from ..models import ReportImage, ReportStatus
from ..schemas import ImageOut, UploadRules
from ..uploads import ALLOWED_LABELS, delete_file, detect_image_type, image_path, media_type_for, save_image
from .reports import get_visible_report

router = APIRouter(tags=["images"])


@router.get("/upload-rules", response_model=UploadRules)
def upload_rules():
    """The frontend shows these next to the upload button (FR-13)."""
    return UploadRules(
        allowed_types=ALLOWED_LABELS,
        max_bytes=settings.max_image_bytes,
        max_images_per_report=settings.max_images_per_report,
    )


def get_editable_report(db, report_id, user):
    """Only the owner may change photos, and only while the report is active (FR-17, FR-18)."""
    report = get_visible_report(db, report_id, user)
    if report.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only change photos on your own reports")
    if report.status != ReportStatus.open:
        raise HTTPException(status.HTTP_409_CONFLICT, "Photos can only be changed on active reports")
    return report


@router.post("/reports/{report_id}/images", response_model=ImageOut, status_code=status.HTTP_201_CREATED)
def upload_image(report_id: int, file: UploadFile, user: CurrentUser, db: DbSession):
    report = get_editable_report(db, report_id, user)
    if len(report.images) >= settings.max_images_per_report:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"A report can have at most {settings.max_images_per_report} photos")

    # Read one byte more than the limit: if we get it, the file is too big (NFR-P03).
    # Nothing has been stored yet at this point.
    data = file.file.read(settings.max_image_bytes + 1)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file is empty")
    if len(data) > settings.max_image_bytes:
        raise HTTPException(413, f"Image is larger than {settings.max_image_bytes // (1024 * 1024)} MB")
    kind = detect_image_type(data)
    if kind is None:
        raise HTTPException(415, "Only " + ", ".join(ALLOWED_LABELS) + " images are allowed")

    name = save_image(data, kind)
    image = ReportImage(report_id=report.id, file_path=name)
    db.add(image)
    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_file(name)  # do not leave an orphan file behind
        raise
    db.refresh(image)
    return image


@router.get("/images/{image_id}")
def get_image(image_id: int, user: CurrentUser, db: DbSession):
    image = db.get(ReportImage, image_id)
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    get_visible_report(db, image.report_id, user)  # same visibility rules as the report itself
    path = image_path(image.file_path)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    return FileResponse(
        path,
        media_type=media_type_for(image.file_path),
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600"},
    )


@router.delete("/reports/{report_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_image(report_id: int, image_id: int, user: CurrentUser, db: DbSession):
    report = get_editable_report(db, report_id, user)
    image = db.get(ReportImage, image_id)
    if image is None or image.report_id != report.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    name = image.file_path
    db.delete(image)
    db.commit()
    delete_file(name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
