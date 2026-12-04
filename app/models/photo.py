from datetime import datetime

<<<<<<< HEAD
from sqlalchemy import Boolean, DateTime, ForeignKey, String, false
=======
from sqlalchemy import DateTime, ForeignKey, String
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


<<<<<<< HEAD
PHOTO_RECOGNITION_REGION = "general"


=======
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
class Photo(Base):
    __tablename__ = "photos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    width: Mapped[int]
    height: Mapped[int]
    size_bytes: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
<<<<<<< HEAD
    recognized_material: Mapped[str | None] = mapped_column(String(50))
    recognized_item: Mapped[str | None] = mapped_column(String(200))
    recognition_checked: Mapped[bool] = mapped_column(Boolean, server_default=false())
=======
>>>>>>> 6a969808390df0fc101d439a4c119848ae21d716
