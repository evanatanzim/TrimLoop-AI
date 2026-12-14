from uuid import UUID, uuid4
from decimal import Decimal
from sqlalchemy import String, Numeric, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, TimestampMixin


class Material(TimestampMixin, Base):
    __tablename__ = 'materials'
    __table_args__ = (
        CheckConstraint('quantity >= 0', name='material_quantity_valid'),
        CheckConstraint('unit_cost >= 0', name='material_cost_valid'),
        CheckConstraint("unit in ('pcs','metre','cone')", name='material_unit_valid'),
        CheckConstraint("ownership in ('factory','buyer','unknown')", name='material_owner_valid'),
        CheckConstraint("restriction in ('allowed','restricted','unknown')", name='material_restriction_valid'),
        CheckConstraint("quality_status in ('approved','pending','rejected')", name='material_quality_valid'),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    material_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(40), index=True)
    specification: Mapped[str] = mapped_column(String(120))
    colour: Mapped[str] = mapped_column(String(60))
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    unit: Mapped[str] = mapped_column(String(10))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    buyer: Mapped[str] = mapped_column(String(100), default='')
    ownership: Mapped[str] = mapped_column(String(20))
    restriction: Mapped[str] = mapped_column(String(20))
    quality_status: Mapped[str] = mapped_column(String(20))
    warehouse_location: Mapped[str] = mapped_column(String(80))
    source_order: Mapped[str] = mapped_column(String(80), default='')
