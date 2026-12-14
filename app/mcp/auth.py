from starlette.requests import Request
from starlette.responses import JSONResponse
from app.db.session import session_factory
from app.modules.users.services import UserService
from app.modules.users.repositories import UserRepository
from app.core.errors import AppError, Unauthorized, Forbidden


class AdminMCP:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        request = Request(scope, receive)
        try:
            origin = request.headers.get('origin')
            if origin and origin not in ('https://' + request.headers.get('host', ''), 'http://' + request.headers.get('host', '')):
                raise Forbidden('Origin not allowed')
            header = request.headers.get('authorization', '')
            scheme, _, token = header.partition(' ')
            if scheme.lower() != 'bearer' or not token:
                raise Unauthorized('Authentication required')
            async with session_factory()() as session:
                user = await UserService(UserRepository(session)).current_user(token)
                if user.role != 'admin':
                    raise Forbidden('Admin access required')
        except AppError as error:
            headers = {'WWW-Authenticate': 'Bearer'} if error.status == 401 else None
            await JSONResponse({'detail': str(error)}, status_code=error.status, headers=headers)(scope, receive, send)
            return
        await self.app(scope, receive, send)
