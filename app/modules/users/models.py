from uuid import UUID, uuid4
from sqlalchemy import String, Boolean, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = 'users'
    __table_args__ = (CheckConstraint("role in ('admin','officer')", name='user_role_valid'),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default='officer', server_default='officer')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default='true')
