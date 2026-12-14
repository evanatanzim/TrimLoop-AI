from typing import Annotated
from fastapi import Depends
from app.db.session import SessionDep
from app.modules.materials.repositories import MaterialRepository
from app.modules.materials.services import MaterialService


def get_material_service(session: SessionDep):
    return MaterialService(MaterialRepository(session))


MaterialServiceDep = Annotated[MaterialService, Depends(get_material_service)]
