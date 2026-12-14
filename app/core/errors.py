from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError


class AppError(Exception):
    status = 400


class NotFound(AppError):
    status = 404


class Conflict(AppError):
    status = 409


class Unauthorized(AppError):
    status = 401


class Forbidden(AppError):
    status = 403


class Unavailable(AppError):
    status = 503


def register_handlers(app):
    @app.exception_handler(AppError)
    async def handle_error(request: Request, error: AppError):
        headers = {'WWW-Authenticate': 'Bearer'} if error.status == 401 else None
        return JSONResponse({'detail': str(error)}, status_code=error.status, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, error: RequestValidationError):
        # Do not echo the submitted password or other input values.
        issues = [{'loc': list(e['loc']), 'msg': e['msg']} for e in error.errors()]
        return JSONResponse({'detail': issues}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def handle_database(request: Request, error: SQLAlchemyError):
        return JSONResponse({'detail': 'Database operation failed'}, status_code=500)
