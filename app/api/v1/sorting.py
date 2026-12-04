from typing import Annotated
<<<<<<< HEAD
from uuid import UUID
=======
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.v1.auth import Database, current_session
<<<<<<< HEAD
from app.api.v1.photos import owned_photo
from app.core.config import settings
from app.models.photo import PHOTO_RECOGNITION_REGION
from app.models.progress import SortingEvent
from app.models.sorting import SortingGuidance
from app.models.user import AuthSession
from app.schemas.sorting import GuidanceResponse, MaterialResponse, RecognitionResult, SortingRequest, SortingResponse
from app.services.recognition import recognize_image, verified_material
=======
from app.models.sorting import SortingGuidance
from app.models.user import AuthSession
from app.schemas.sorting import GuidanceResponse, MaterialResponse, SortingRequest, SortingResponse
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716

router = APIRouter(tags=["sorting"])
Authenticated = Annotated[AuthSession, Depends(current_session)]


@router.get("/waste/materials", response_model=list[MaterialResponse])
def materials(
    db: Database,
    session: Authenticated,
    region_code: Annotated[str, Query(min_length=1, max_length=50, pattern=r"^[a-z][a-z0-9_]*$")] = "general",
):
    return db.scalars(select(SortingGuidance).where(SortingGuidance.region_code == region_code)
                      .order_by(SortingGuidance.material_code)).all()


@router.post("/sorting/recommendation", response_model=SortingResponse)
def recommendation(body: SortingRequest, db: Database, session: Authenticated):
    recognition = body.recognition
    if recognition.needs_clarification or recognition.material_code is None:
        return SortingResponse(status="needs_clarification", recognition=recognition,
                               clarification_question=recognition.clarification_question or
                               "Уточните материал или пришлите фотографию маркировки.")
    guidance = db.scalar(select(SortingGuidance).where(
        SortingGuidance.material_code == recognition.material_code,
        SortingGuidance.region_code == body.region_code,
    ))
    if guidance is None:
        return SortingResponse(status="rules_not_available", recognition=recognition)
    if guidance.category_code != recognition.category_code:
        raise HTTPException(status_code=422, detail="Material does not belong to the supplied category")
    return SortingResponse(status="ready", recognition=recognition,
                           guidance=GuidanceResponse.model_validate(guidance, from_attributes=True))
<<<<<<< HEAD


@router.post("/photos/{photo_id}/recognition", response_model=SortingResponse)
def recognize_photo(photo_id: UUID, db: Database, session: Authenticated, recheck: bool = False):
    user_id = session.user_id
    photo = owned_photo(photo_id, user_id, db, lock=True)
    region = PHOTO_RECOGNITION_REGION
    existing_event = select(SortingEvent.id).where(SortingEvent.photo_reference == str(photo_id))
    if recheck and db.scalar(existing_event):
        raise HTTPException(status_code=409, detail="Sorting already confirmed for this photo")
    if recheck or not photo.recognition_checked:
        choices = {
            code: (category, name)
            for code, category, name in db.execute(
                select(SortingGuidance.material_code, SortingGuidance.category_code, SortingGuidance.material_name)
                .where(SortingGuidance.region_code == region).order_by(SortingGuidance.material_code)
            )
        }
        db.rollback()
        if not choices:
            raise HTTPException(status_code=503, detail="Material catalogue unavailable")
        try:
            jpeg = (settings.photo_storage_dir / f"{photo_id}.jpg").read_bytes()
        except OSError:
            raise HTTPException(status_code=503, detail="Photo storage unavailable") from None

        classification = recognize_image(jpeg, choices)
        # Re-read after inference. Another request may have assigned a material or deleted this photo.
        photo = owned_photo(photo_id, user_id, db, lock=True)
        if recheck and db.scalar(existing_event):
            raise HTTPException(status_code=409, detail="Sorting already confirmed for this photo")
        if recheck or not photo.recognition_checked:
            material_code = verified_material(classification, choices)
            if material_code is None:
                if photo.recognition_checked:
                    photo.recognized_material = None
                    photo.recognized_item = None
                    photo.recognition_checked = False
                    db.commit()
                if classification.subject == "person":
                    question = "На снимке человек. Загрузите фото отходов, которые хотите отсортировать."
                elif classification.subject != "waste":
                    question = "Не удалось увидеть отходы. Загрузите фото одного предмета для сортировки."
                elif classification.category_code == "plastic" and classification.plastic_marking is None:
                    question = "На фото не видно подходящей маркировки пластика. Сфотографируйте её крупным планом."
                else:
                    question = "Материал не удалось подтвердить. Пришлите фото предмета отдельно или покажите маркировку."
                return SortingResponse(
                    status="needs_clarification",
                    recognition=RecognitionResult(
                        item_name=classification.item_name if classification.subject == "waste" else "Предмет не определён",
                        category_code="unknown", needs_clarification=True, clarification_question=question,
                    ),
                    clarification_question=question,
                )
            photo.recognized_material = material_code
            photo.recognized_item = classification.item_name
            photo.recognition_checked = True

    guidance = db.scalar(select(SortingGuidance).where(
        SortingGuidance.material_code == photo.recognized_material,
        SortingGuidance.region_code == region,
    ))
    if guidance is None:
        return SortingResponse(
            status="rules_not_available",
            recognition=RecognitionResult(
                item_name=photo.recognized_item, category_code="unknown",
                material_code=photo.recognized_material, needs_clarification=False,
            ),
        )
    result = SortingResponse(
        status="ready",
        recognition=RecognitionResult(
            item_name=photo.recognized_item, category_code=guidance.category_code,
            material_code=guidance.material_code, needs_clarification=False,
        ),
        guidance=GuidanceResponse.model_validate(guidance, from_attributes=True),
    )
    if db.is_modified(photo):
        db.commit()
    return result
=======
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
