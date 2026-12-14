from uuid import UUID
from fastapi import APIRouter, Query
from app.modules.materials.dependencies import MaterialServiceDep
from app.modules.materials.schemas import MaterialCreate, MaterialRead, MaterialUpdate, Quality, Restriction
from app.modules.users.dependencies import CurrentUser, AdminUser

router = APIRouter(prefix='/materials', tags=['Materials'])


@router.get('', response_model=list[MaterialRead])
async def list_materials(service: MaterialServiceDep, user: CurrentUser,
                         q: str | None = Query(None, max_length=120), category: str | None = None,
                         quality_status: Quality | None = None, restriction: Restriction | None = None):
    return await service.list(q, category, quality_status, restriction)


@router.post('', response_model=MaterialRead, status_code=201)
async def create_material(data: MaterialCreate, service: MaterialServiceDep, user: AdminUser):
    return await service.create(data)


@router.get('/{material_id}', response_model=MaterialRead)
async def get_material(material_id: UUID, service: MaterialServiceDep, user: CurrentUser):
    return await service.get(material_id)


@router.patch('/{material_id}', response_model=MaterialRead)
async def update_material(material_id: UUID, data: MaterialUpdate, service: MaterialServiceDep, user: AdminUser):
    return await service.update(material_id, data)


@router.delete('/{material_id}')
async def delete_material(material_id: UUID, service: MaterialServiceDep, user: AdminUser):
    await service.delete(material_id)
    return {'message': 'Material deleted'}
