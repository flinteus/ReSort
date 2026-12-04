<<<<<<< HEAD
import json
=======
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.database import engine
from app.models.collection_point import CollectionPoint, CollectionPointMaterial
from app.models.photo import Photo
from app.models.progress import SortingEvent, UserAchievement
from app.models.user import User
<<<<<<< HEAD
from app.services.recognition import ImageClassification, recognize_image, verified_material
from test_auth import auth_client, headers, register_and_login  # noqa: F401
from test_photos import photo_client, picture, upload  # noqa: F401
=======
from test_auth import auth_client, headers, register_and_login  # noqa: F401
from test_photos import photo_client, upload  # noqa: F401
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716


@pytest.fixture
def progress_client(photo_client):
    return photo_client


def confirm(client, photo_id, material="pet", key=None, **extra):
    return client.post("/api/v1/sorting-events", headers={"Idempotency-Key": key or str(uuid4())},
                       json={"photo_id": photo_id, "material_code": material, "confirmed": True, **extra})


<<<<<<< HEAD
def recognized_photo(client, db, material="pet"):
    photo_id = upload(client).json()["id"]
    photo = db.get(Photo, photo_id)
    photo.recognized_material = material
    photo.recognized_item = "Предмет"
    photo.recognition_checked = True
    db.commit()
    return photo_id


@pytest.mark.parametrize(("category", "material"), [("organic", "hdpe"), ("organic", None)])
def test_photo_recognition_required_and_material_must_match(progress_client, monkeypatch, category, material):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    assert confirm(client, photo, material="food_scraps").status_code == 422
    monkeypatch.setattr("app.api.v1.sorting.recognize_image",
                        lambda jpeg, choices: ImageClassification(subject="waste", item_name="Банановая кожура", category_code=category, material_code=material, plastic_marking=None, food_kind="plant"))
    result = client.post(f"/api/v1/photos/{photo}/recognition")
    assert result.status_code == 200 and result.json()["status"] == "ready"
    assert result.json()["guidance"]["material_code"] == "food_scraps"
    assert result.json()["guidance"]["preparation_steps"]
    assert confirm(client, photo, material="cardboard").status_code == 422
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 0
    assert confirm(client, photo, material="food_scraps").status_code == 201


@pytest.mark.parametrize(("item", "kind", "model_code", "guide_code"), [
    ("кусок торта", "solid", "food_scraps", "prepared_food_scraps"),
    ("шашлык", "solid", None, "prepared_food_scraps"),
    ("мороженое", "solid", None, "prepared_food_scraps"),
    ("остатки блюда", "unsure", None, "prepared_food_scraps"),
    ("суп", "liquid", "prepared_food_scraps", "liquid_food_scraps"),
    ("морковные очистки", "plant", "prepared_food_scraps", "food_scraps"),
])
def test_food_kind_selects_shared_guidance(progress_client, monkeypatch, item, kind, model_code, guide_code):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    result = ImageClassification(subject="waste", item_name=item, category_code="organic", material_code=model_code,
                                 plastic_marking=None, food_kind=kind)
    monkeypatch.setattr("app.api.v1.sorting.recognize_image", lambda jpeg, choices: result)
    response = client.post(f"/api/v1/photos/{photo}/recognition")
    assert response.status_code == 200
    guide = response.json()["guidance"]
    assert guide["material_code"] == guide_code
    assert any("серый бак" in step for step in guide["preparation_steps"])


def test_pending_banana_with_old_material_is_corrected(progress_client, monkeypatch):
    client, db = progress_client
    photo_id = recognized_photo(client, db, "hdpe")
    photo = db.get(Photo, photo_id)
    photo.recognized_item = "банан"
    photo.recognition_checked = False
    db.commit()
    monkeypatch.setattr("app.api.v1.sorting.recognize_image",
                        lambda jpeg, choices: ImageClassification(subject="waste", item_name="банан", category_code="organic",
                                                                  material_code="food_scraps", plastic_marking=None))

    assert client.get("/api/v1/photos/pending").json()["id"] == photo_id
    assert confirm(client, photo_id, material="hdpe").status_code == 422
    response = client.post(f"/api/v1/photos/{photo_id}/recognition")
    assert response.status_code == 200
    assert response.json()["guidance"]["material_code"] == "food_scraps"
    db.refresh(photo)
    assert photo.recognized_material == "food_scraps"
    assert confirm(client, photo_id, material="food_scraps").status_code == 201
    assert client.get("/api/v1/photos/pending").json() is None


def test_plastic_banana_is_not_food(progress_client, monkeypatch):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    monkeypatch.setattr("app.api.v1.sorting.recognize_image",
                        lambda jpeg, choices: ImageClassification(subject="waste", item_name="пластиковый банан", category_code="plastic", material_code="hdpe", plastic_marking="2"))
    result = client.post(f"/api/v1/photos/{photo}/recognition")
    assert result.status_code == 200
    assert result.json()["guidance"]["material_code"] == "hdpe"


@pytest.mark.parametrize(("item", "category", "material", "marking"), [
    ("банка", "glass", "aluminum_can", None),
    ("картонная коробка", "plastic", "hdpe", "2"),
    ("стеклянная банка", "metal", "steel_can", None),
    ("пластиковая бутылка", "plastic", "pet", None),
    ("пластиковая бутылка", "plastic", "pet", "2"),
])
def test_conflicting_material_cannot_be_confirmed(progress_client, monkeypatch, item, category, material, marking):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    result = ImageClassification(subject="waste", item_name=item, category_code=category, material_code=material,
                                 plastic_marking=marking)
    monkeypatch.setattr("app.api.v1.sorting.recognize_image", lambda jpeg, choices: result)
    response = client.post(f"/api/v1/photos/{photo}/recognition")
    assert response.status_code == 200 and response.json()["status"] == "needs_clarification"
    assert confirm(client, photo, material=material).status_code == 422


@pytest.mark.parametrize(("separate_check", "expected"), [
    ('{"category_code":"glass","plastic_marking":null}', "glass_container"),
    ('{"category_code":"plastic","plastic_marking":"1"}', None),
    ('{"category_code":null,"plastic_marking":null}', None),
])
def test_container_recognition_needs_agreement(monkeypatch, separate_check, expected):
    responses = iter([
        '{"subject":"waste","item_name":"стеклянная банка","category_code":"glass","material_code":"glass_container","plastic_marking":null}',
        separate_check,
    ])
    monkeypatch.setattr("app.services.recognition.ollama_response", lambda *args: next(responses))
    catalogue = {"glass_container": ("glass", "Стеклотара"), "pet": ("plastic", "ПЭТ")}
    assert recognize_image(picture(), catalogue).material_code == expected


def test_food_consistency_detects_liquid_with_solid_pieces(monkeypatch):
    responses = iter([
        '{"subject":"waste","item_name":"суп с овощами","category_code":"organic","material_code":null,"plastic_marking":null,"food_kind":"solid"}',
        '{"food_visible":true,"is_pourable":true}',
    ])
    monkeypatch.setattr("app.services.recognition.ollama_response", lambda *args: next(responses))
    catalogue = {"prepared_food_scraps": ("organic", "Твёрдые остатки еды"),
                 "liquid_food_scraps": ("organic", "Жидкие пищевые отходы")}
    assert recognize_image(picture(), catalogue).food_kind == "liquid"


def test_recheck_updates_cached_name_for_the_same_photo(progress_client, monkeypatch):
    client, db = progress_client
    photo_id = recognized_photo(client, db, "prepared_food_scraps")
    photo = db.get(Photo, photo_id)
    photo.recognized_item = "кусок торта"
    db.commit()

    result = ImageClassification(subject="waste", item_name="шашлык", category_code="organic", material_code=None,
                                 plastic_marking=None, food_kind="solid")
    monkeypatch.setattr("app.api.v1.sorting.recognize_image", lambda jpeg, choices: result)
    path = f"/api/v1/photos/{photo_id}/recognition"
    assert client.post(path).json()["recognition"]["item_name"] == "кусок торта"
    response = client.post(path, params={"recheck": True})
    assert response.status_code == 200
    assert response.json()["recognition"]["item_name"] == "шашлык"
    assert response.json()["guidance"]["material_code"] == "prepared_food_scraps"
    assert client.post(path).json()["recognition"]["item_name"] == "шашлык"
    assert confirm(client, photo_id, material="prepared_food_scraps").status_code == 201
    assert client.post(path, params={"recheck": True}).status_code == 409


def test_recheck_clears_unconfirmed_material_if_uncertain(progress_client, monkeypatch):
    client, db = progress_client
    photo_id = recognized_photo(client, db, "pet")
    result = ImageClassification(subject="waste", item_name="бутылка", category_code="plastic", material_code=None,
                                 plastic_marking=None)
    monkeypatch.setattr("app.api.v1.sorting.recognize_image", lambda jpeg, choices: result)
    response = client.post(f"/api/v1/photos/{photo_id}/recognition", params={"recheck": True})
    assert response.status_code == 200 and response.json()["status"] == "needs_clarification"
    assert confirm(client, photo_id).status_code == 422


@pytest.mark.parametrize(("subject", "message"), [
    ("person", "На снимке человек"),
    ("other", "Не удалось увидеть отходы"),
])
def test_non_waste_photo_cannot_be_confirmed(progress_client, monkeypatch, subject, message):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    result = ImageClassification(subject=subject, item_name="Портрет или фон", category_code="plastic",
                                 material_code="hdpe", plastic_marking="2")
    monkeypatch.setattr("app.api.v1.sorting.recognize_image", lambda jpeg, choices: result)
    response = client.post(f"/api/v1/photos/{photo}/recognition")
    assert response.status_code == 200
    assert response.json()["status"] == "needs_clarification"
    assert message in response.json()["clarification_question"]
    assert response.json()["guidance"] is None
    assert confirm(client, photo, material="hdpe").status_code == 422
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 0


@pytest.mark.parametrize(("subject", "food_visible", "expected"), [
    ("other", True, "food_scraps"),
    ("other", False, None),
    ("person", True, None),
])
def test_food_recheck_resolves_conflicting_subject_without_accepting_portraits(
    monkeypatch, subject, food_visible, expected,
):
    first = ImageClassification(subject=subject, item_name="Продукт", category_code="organic",
                                material_code=None, plastic_marking=None, food_kind="plant")
    second = json.dumps({"food_visible": food_visible, "is_pourable": False})
    responses = iter([first.model_dump_json(), second])
    monkeypatch.setattr("app.services.recognition.ollama_response", lambda *args: next(responses))
    catalogue = {"food_scraps": ("organic", "Растительные отходы")}
    result = recognize_image(picture(), catalogue)
    assert verified_material(result, catalogue) == expected
    assert (next(responses, None) is not None) == (subject == "person")


def test_first_confirmation_and_replay(progress_client):
    client, db = progress_client
=======
def test_first_confirmation_and_replay(progress_client):
    client, _ = progress_client
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    initial = client.get("/api/v1/users/me/tree").json()
    assert initial["stage"] == "seed" and initial["sorting_count"] == 0
    assert client.get("/api/v1/users/me/achievements").json() == []
    assert len(client.get("/api/v1/achievements").json()) == 4
<<<<<<< HEAD
    photo = recognized_photo(client, db)
=======
    photo = upload(client).json()["id"]
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    key = str(uuid4())
    response = confirm(client, photo, key=key)
    assert response.status_code == 201
    result = response.json()
    assert result["event"]["photo_id"] == photo
    assert result["tree"]["stage"] == "sprout"
    assert [a["code"] for a in result["awarded_achievements"]] == ["first_sort"]
    repeated = confirm(client, photo, key=key)
    assert repeated.status_code == 200 and repeated.json() == result
    assert confirm(client, photo).status_code == 409
    assert confirm(client, photo, material="paper", key=key).status_code == 409
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 1
    assert client.get("/api/v1/sorting-events").json()["total"] == 1
    assert client.get(f"/api/v1/sorting-events/{result['event']['id']}").json() == result["event"]


def test_milestones_and_tree_stages(progress_client):
<<<<<<< HEAD
    client, db = progress_client
    expected = {1: "sprout", 2: "sprout", 3: "sapling", 5: "sapling", 6: "young_tree", 10: "young_tree", 11: "mature_tree"}
    awards = []
    for count in range(1, 12):
        material = ["pet", "paper", "glass_container"][(count - 1) % 3]
        photo = recognized_photo(client, db, material)
        response = confirm(client, photo, material=material)
=======
    client, _ = progress_client
    expected = {1: "sprout", 2: "sprout", 3: "sapling", 5: "sapling", 6: "young_tree", 10: "young_tree", 11: "mature_tree"}
    awards = []
    for count in range(1, 12):
        photo = upload(client).json()["id"]
        response = confirm(client, photo, material=["pet", "paper", "glass_container"][(count - 1) % 3])
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
        assert response.status_code == 201
        result = response.json()
        assert result["tree"]["sorting_count"] == count
        if count in expected:
            assert result["tree"]["stage"] == expected[count]
        awards.extend(a["code"] for a in result["awarded_achievements"])
    assert sorted(awards) == ["first_sort", "materials_3", "sorting_10", "sorting_5"]
    tree = client.get("/api/v1/users/me/tree").json()
    assert tree["distinct_materials"] == 3 and tree["unlocked_achievements"] == 4
    assert tree["next_stage_at"] is None and tree["progress_percent"] == 100
    assert len(client.get("/api/v1/users/me/achievements").json()) == 4
    page = client.get("/api/v1/sorting-events?limit=2&offset=3").json()
    assert page["total"] == 11 and len(page["items"]) == 2


def test_photo_deletion_preserves_progress_and_idempotency(progress_client):
<<<<<<< HEAD
    client, db = progress_client
    photo = recognized_photo(client, db)
=======
    client, _ = progress_client
    photo = upload(client).json()["id"]
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    key = str(uuid4())
    event_id = confirm(client, photo, key=key).json()["event"]["id"]
    assert client.delete(f"/api/v1/photos/{photo}").status_code == 204
    assert client.get(f"/api/v1/sorting-events/{event_id}").json()["photo_id"] is None
    assert confirm(client, photo, key=key).status_code == 200
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 1


def test_private_history_and_photo_ownership(progress_client):
<<<<<<< HEAD
    client, db = progress_client
    photo = recognized_photo(client, db)
=======
    client, _ = progress_client
    photo = upload(client).json()["id"]
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    event_id = confirm(client, photo).json()["event"]["id"]
    _, _, other_tokens = register_and_login(client)
    client.headers.update(headers(other_tokens))
    assert confirm(client, photo).status_code == 404
    assert client.get(f"/api/v1/sorting-events/{event_id}").status_code == 404
    assert client.get("/api/v1/sorting-events").json()["total"] == 0
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 0
    del client.headers["Authorization"]
    assert confirm(client, photo).status_code == 401
    assert client.get("/api/v1/users/me/tree").status_code == 401
    assert client.get("/api/v1/users/me/achievements").status_code == 401


@pytest.mark.parametrize("changes", [{"confirmed": False}, {"confirmed": 1}, {"confirmed": "true"}, {"material_code": "INVALID"}, {"awarded_points": 100}])
def test_confirmation_contract(progress_client, changes):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    assert confirm(client, photo, **changes).status_code == 422
    assert client.get("/api/v1/users/me/tree").json()["sorting_count"] == 0


def test_missing_key_and_material(progress_client):
    client, _ = progress_client
    photo = upload(client).json()["id"]
    assert client.post("/api/v1/sorting-events", json={"photo_id": photo, "material_code": "pet", "confirmed": True}).status_code == 422
    assert confirm(client, photo, material="unknown").status_code == 422
    assert confirm(client, photo, region_code="unknown").status_code == 422


def test_point_must_accept_material(progress_client):
    client, db = progress_client
    point = CollectionPoint(id=str(uuid4()), source_code="progress_test", external_id=str(uuid4()),
                            name="Test point", city="Test", address="Test", latitude=0, longitude=0,
                            opening_hours="Test", timezone="UTC", website=None, notes="", is_active=True,
                            source_url="https://example.com", reviewed_at=date(2026, 1, 1), reviewed_by="Test")
    point.materials = [CollectionPointMaterial(material_code="pet", region_code="general", notes="Test restriction")]
    db.add(point); db.commit()
<<<<<<< HEAD
    paper = recognized_photo(client, db, "paper")
    assert confirm(client, paper, material="paper", collection_point_id=point.id).status_code == 422
    photo = recognized_photo(client, db)
    result = confirm(client, photo, collection_point_id=point.id)
    assert result.status_code == 201
    assert result.json()["event"]["collection_point_name"] == "Test point"
    second_photo = recognized_photo(client, db)
=======
    photo = upload(client).json()["id"]
    assert confirm(client, photo, material="paper", collection_point_id=point.id).status_code == 422
    result = confirm(client, photo, collection_point_id=point.id)
    assert result.status_code == 201
    assert result.json()["event"]["collection_point_name"] == "Test point"
    second_photo = upload(client).json()["id"]
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    point.is_active = False; db.commit()
    assert confirm(client, second_photo, collection_point_id=point.id).status_code == 404


def test_transaction_failure_rolls_back_event_and_awards(progress_client, monkeypatch):
    client, db = progress_client
<<<<<<< HEAD
    photo = recognized_photo(client, db)
=======
    photo = upload(client).json()["id"]
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
    user_id = db.get(Photo, photo).user_id
    def fail():
        raise RuntimeError("Simulated commit failure")
    monkeypatch.setattr(db, "commit", fail)
    with pytest.raises(RuntimeError, match="Simulated"):
        confirm(client, photo)
    assert db.scalar(select(func.count()).select_from(SortingEvent).where(SortingEvent.user_id == user_id)) == 0
    assert db.scalar(select(func.count()).select_from(UserAchievement).where(UserAchievement.user_id == user_id)) == 0


def test_concurrent_confirmation_awards_once():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi.testclient import TestClient
    from app.main import app
    user_id = None
    try:
        with TestClient(app) as client:
            _, user, tokens = register_and_login(client)
            user_id = user["id"]
        photo_id = str(uuid4())
        with Session(engine) as db:
<<<<<<< HEAD
            db.add(Photo(id=photo_id, user_id=user_id, width=1, height=1, size_bytes=1, created_at=utcnow(),
                         recognized_material="pet", recognized_item="Бутылка", recognition_checked=True))
=======
            db.add(Photo(id=photo_id, user_id=user_id, width=1, height=1, size_bytes=1, created_at=utcnow()))
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
            db.commit()
        barrier = Barrier(2)
        key = str(uuid4())
        def send():
            with TestClient(app) as client:
                client.headers.update(headers(tokens))
                barrier.wait(timeout=10)
                return confirm(client, photo_id, key=key)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: send(), range(2)))
        assert sorted(r.status_code for r in results) == [200, 201]
        assert len({r.json()["event"]["id"] for r in results}) == 1
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(SortingEvent).where(SortingEvent.user_id == user_id)) == 1
            assert db.scalar(select(func.count()).select_from(UserAchievement).where(UserAchievement.user_id == user_id)) == 1
    finally:
        if user_id:
            with Session(engine) as db:
                db.execute(delete(User).where(User.id == user_id)); db.commit()
