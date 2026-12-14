from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from app.core.errors import Conflict
from app.modules.materials.models import Material


class MaterialRepository:
    def __init__(self, session):
        self.session = session

    async def list(self, q=None, category=None, quality_status=None, restriction=None):
        stmt = select(Material)
        if q:
            pattern = '%' + q + '%'
            stmt = stmt.where(or_(Material.name.ilike(pattern), Material.material_code.ilike(pattern), Material.specification.ilike(pattern)))
        if category:
            stmt = stmt.where(func.lower(Material.category) == category.lower())
        if quality_status:
            stmt = stmt.where(Material.quality_status == quality_status)
        if restriction:
            stmt = stmt.where(Material.restriction == restriction)
        return (await self.session.scalars(stmt.order_by(Material.material_code).limit(500))).all()

    async def get(self, material_id):
        return await self.session.get(Material, material_id)

    async def by_code(self, code):
        return await self.session.scalar(select(Material).where(Material.material_code == code.upper()))

    async def matching(self, match):
        stmt = select(Material).where(
            func.lower(Material.category) == match.category.lower(),
            func.lower(Material.specification) == match.specification.lower(),
            func.lower(Material.colour) == match.colour.lower(),
            Material.unit == match.unit,
            Material.quantity > 0,
        ).order_by(Material.material_code)
        return (await self.session.scalars(stmt)).all()

    async def save(self, material):
        self.session.add(material)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise Conflict('Material code already exists or constraint failed') from None
        await self.session.refresh(material)
        return material

    async def delete(self, material):
        await self.session.delete(material)
        await self.session.commit()
