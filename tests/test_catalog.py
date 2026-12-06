"""Structural checks do not assert that external sources have been editorially reviewed."""
import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.sorting import GuidanceImport

CATALOG = Path(__file__).resolve().parents[1] / "catalog" / "waste-guidance.json"


def test_catalog_has_unique_materials_and_valid_structure():
    records = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert len(records) == 15
    assert len({(r["material_code"], r["region_code"]) for r in records}) == len(records)
    checked = TypeAdapter(list[GuidanceImport]).validate_python(records)
    assert {r.category_code for r in checked} == {"paper", "glass", "metal", "plastic", "hazardous", "electronics", "organic"}
    assert all(r.region_code == "general" for r in checked)
    assert all(
        source.url.host in {"www.epa.gov", "eco-pro.ru", "food-waster.ru", "www.mosvodokanal.ru"}
        for record in checked for source in record.sources
    )
    by_code = {record.material_code: record for record in checked}
    for code in ("food_scraps", "prepared_food_scraps", "liquid_food_scraps"):
        assert any("серый бак" in step for step in by_code[code].preparation_steps)


def test_catalog_requires_review_metadata():
    records = json.loads(CATALOG.read_text(encoding="utf-8"))
    del records[0]["reviewed_at"]
    with pytest.raises(ValidationError):
        TypeAdapter(list[GuidanceImport]).validate_python(records)
