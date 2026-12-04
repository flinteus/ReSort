from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


PHOTO_RECOGNITION_REGION = "general"


class Photo(Base):
    __tablename__ = "photos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    width: Mapped[int]
    height: Mapped[int]
    size_bytes: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recognized_material: Mapped[str | None] = mapped_column(String(50))
    recognized_item: Mapped[str | None] = mapped_column(String(200))
    recognition_checked: Mapped[bool] = mapped_column(Boolean, server_default=false())
