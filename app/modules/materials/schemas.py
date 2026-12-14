from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Short = Annotated[str, Field(min_length=1, max_length=120)]
Quantity = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=3)]
Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Unit = Literal['pcs', 'metre', 'cone']
Owner = Literal['factory', 'buyer', 'unknown']
Restriction = Literal['allowed', 'restricted', 'unknown']
Quality = Literal['approved', 'pending', 'rejected']


class MaterialCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    material_code: str = Field(min_length=1, max_length=40)
    name: Short
    category: str = Field(min_length=1, max_length=40)
    specification: Short
    colour: str = Field(min_length=1, max_length=60)
    quantity: Quantity
    unit: Unit
    unit_cost: Price
    buyer: str = Field(default='', max_length=100)
    ownership: Owner = 'unknown'
    restriction: Restriction = 'unknown'
    quality_status: Quality = 'pending'
    warehouse_location: str = Field(min_length=1, max_length=80)
    source_order: str = Field(default='', max_length=80)

    @field_validator('material_code')
    @classmethod
    def normalize_code(cls, value):
        return value.upper()

    @field_validator('category', 'colour')
    @classmethod
    def normalize_text(cls, value):
        return value.lower()

    @model_validator(mode='after')
    def whole_pieces(self):
        if self.unit in ('pcs', 'cone') and self.quantity % 1:
            raise ValueError('Pieces and cones must be whole numbers')
        return self


class MaterialRead(MaterialCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class MaterialUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    material_code: str | None = None
    name: str | None = None
    category: str | None = None
    specification: str | None = None
    colour: str | None = None
    quantity: Decimal | None = None
    unit: Unit | None = None
    unit_cost: Decimal | None = None
    buyer: str | None = None
    ownership: Owner | None = None
    restriction: Restriction | None = None
    quality_status: Quality | None = None
    warehouse_location: str | None = None
    source_order: str | None = None


class MaterialMatch(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    category: Short
    specification: Short
    colour: Short
    unit: Unit


class PurchaseRequest(MaterialMatch):
    required_quantity: Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=3)]
    purchase_unit_price: Price | None = None

    @model_validator(mode='after')
    def whole_units(self):
        if self.unit in ('pcs', 'cone') and self.required_quantity % 1:
            raise ValueError('Pieces and cones must be whole numbers')
        return self
