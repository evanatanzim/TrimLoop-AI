from app.core.errors import NotFound, Conflict
from app.modules.materials.models import Material
from app.modules.materials.schemas import MaterialCreate, MaterialRead
from app.modules.materials.reuse import estimate, exclusion_reason
from pydantic import ValidationError
from fastapi.exceptions import RequestValidationError


class MaterialService:
    def __init__(self, repo):
        self.repo = repo

    async def list(self, q=None, category=None, quality_status=None, restriction=None):
        return await self.repo.list(q, category, quality_status, restriction)

    async def get(self, material_id):
        material = await self.repo.get(material_id)
        if not material:
            raise NotFound('Material not found')
        return material

    async def by_code(self, code):
        material = await self.repo.by_code(code)
        if not material:
            raise NotFound('Material not found')
        return material

    async def create(self, data):
        if await self.repo.by_code(data.material_code):
            raise Conflict('Material code already exists')
        return await self.repo.save(Material(**data.model_dump()))

    async def update(self, material_id, data):
        material = await self.get(material_id)
        old = MaterialRead.model_validate(material).model_dump(exclude={'id'})
        try:
            values = MaterialCreate.model_validate({**old, **data.model_dump(exclude_unset=True)})
        except ValidationError as error:
            raise RequestValidationError(error.errors()) from None
        for key, value in values.model_dump().items():
            setattr(material, key, value)
        return await self.repo.save(material)

    async def delete(self, material_id):
        await self.repo.delete(await self.get(material_id))

    async def find_reusable(self, match):
        rows = await self.repo.matching(match)
        matches = []
        for row in rows:
            reason = exclusion_reason(row)
            item = MaterialRead.model_validate(row).model_dump(mode='json')
            item.update(eligible=reason is None, reason=reason)
            matches.append(item)
        return {'matches': matches}

    async def shortfall(self, request):
        rows = await self.repo.matching(request)
        return dict(estimate(rows, request.required_quantity, request.purchase_unit_price), unit=request.unit)
