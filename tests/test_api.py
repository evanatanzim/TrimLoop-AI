from unittest.mock import AsyncMock
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import router
from app.core.config import get_settings
from app.core.errors import register_handlers, Unavailable
from app.core.security import create_token, hash_password
from app.db.session import get_session
from app.modules.chat.dependencies import get_chat_service
from app.modules.knowledge.dependencies import get_knowledge_service
from app.modules.materials.dependencies import get_material_service
from app.modules.materials.schemas import MaterialCreate
from app.modules.materials.services import MaterialService
from app.modules.users.dependencies import get_user_service
from app.modules.users.services import UserService


@pytest.fixture
async def api(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost/test_unused')
    monkeypatch.setenv('JWT_SECRET', 'x' * 32)
    monkeypatch.setenv('GEMINI_API_KEY', 'fake-test-key')
    monkeypatch.setenv('EMBEDDING_TOKEN', 'y' * 32)
    get_settings.cache_clear()
    app = FastAPI()
    register_handlers(app)
    app.include_router(router)
    user = SimpleNamespace(id=uuid4(), email='officer@example.com', full_name='Demo Officer',
                           role='officer', is_active=True, hashed_password=hash_password('correct-password'))
    users = AsyncMock()
    users.by_id.return_value = user
    users.by_email.return_value = user
    materials = AsyncMock()
    materials.get.return_value = None
    materials.by_code.return_value = None
    materials.list.return_value = []
    materials.save.side_effect = lambda row: row
    session = AsyncMock()
    chat = AsyncMock()
    chat.reply.return_value = {'reply': 'Confirm with your manager.', 'tool_calls': []}
    knowledge = AsyncMock()
    knowledge.search.return_value = {'found': False, 'chunks': [], 'note': 'No relevant policy found.'}
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_user_service] = lambda: UserService(users)
    app.dependency_overrides[get_material_service] = lambda: MaterialService(materials)
    app.dependency_overrides[get_chat_service] = lambda: chat
    app.dependency_overrides[get_knowledge_service] = lambda: knowledge
    data = {'material_code': 'TEST-001', 'name': 'Button', 'category': 'button',
            'specification': '18L', 'colour': 'black', 'quantity': 10, 'unit': 'pcs',
            'unit_cost': '2.50', 'warehouse_location': 'Rack 1'}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        yield SimpleNamespace(client=client, user=user, users=users, materials=materials,
                              session=session, chat=chat, knowledge=knowledge, data=data,
                              headers={'Authorization': 'Bearer ' + create_token(user.id)})
    get_settings.cache_clear()


@pytest.mark.parametrize('method,path,body', [
    ('GET', '/auth/me', None), ('GET', '/materials', None),
    ('GET', '/materials/' + str(uuid4()), None), ('POST', '/materials', {}),
    ('PATCH', '/materials/' + str(uuid4()), {}), ('DELETE', '/materials/' + str(uuid4()), None),
    ('POST', '/chat', {'message': 'Check stock'}),
    ('POST', '/knowledge/search', {'query': 'Reuse policy'}),
])
async def test_protected_routes_require_token(api, method, path, body):
    response = await api.client.request(method, '/api/v1' + path, json=body)
    assert response.status_code == 401
    assert response.headers['www-authenticate'] == 'Bearer'


@pytest.mark.parametrize('method', ['POST', 'PATCH', 'DELETE'])
async def test_officer_cannot_write(api, method):
    path = '/api/v1/materials' + ('' if method == 'POST' else '/' + str(uuid4()))
    response = await api.client.request(method, path, json=api.data, headers=api.headers)
    assert response.status_code == 403
    api.materials.save.assert_not_awaited()
    api.materials.delete.assert_not_awaited()


@pytest.mark.parametrize('role', ['officer', 'admin'])
async def test_both_roles_can_read_and_chat(api, role):
    api.user.role = role
    for method, path, body in [('GET', '/materials', None), ('GET', '/auth/me', None),
                               ('POST', '/chat', {'message': 'Check stock'}),
                               ('POST', '/knowledge/search', {'query': 'Reuse policy'})]:
        response = await api.client.request(method, '/api/v1' + path, json=body, headers=api.headers)
        assert response.status_code == 200
        assert 'hashed_password' not in response.text


async def test_admin_create_update_delete(api):
    api.user.role = 'admin'
    row = SimpleNamespace(id=uuid4(), **MaterialCreate(**api.data).model_dump())
    api.materials.save.side_effect = None
    api.materials.save.return_value = row
    response = await api.client.post('/api/v1/materials', json=api.data, headers=api.headers)
    assert response.status_code == 201
    api.materials.get.return_value = row
    path = '/api/v1/materials/' + str(row.id)
    response = await api.client.patch(path, json={'quantity': 8}, headers=api.headers)
    assert response.status_code == 200
    assert response.json()['quantity'] == '8'
    assert (await api.client.delete(path, headers=api.headers)).status_code == 200
    api.materials.delete.assert_awaited_once_with(row)


@pytest.mark.parametrize('method', ['GET', 'PATCH', 'DELETE'])
async def test_missing_material(api, method):
    api.user.role = 'admin'
    response = await api.client.request(method, '/api/v1/materials/' + str(uuid4()), json={}, headers=api.headers)
    assert response.status_code == 404


async def test_duplicate_material(api):
    api.user.role = 'admin'
    api.materials.by_code.return_value = object()
    response = await api.client.post('/api/v1/materials', json=api.data, headers=api.headers)
    assert response.status_code == 409


@pytest.mark.parametrize('change', [{'quantity': -1}, {'quantity': 1.5}, {'unit': None},
                                    {'material_code': ''}, {'unit_cost': 'NaN'}])
async def test_invalid_material_create_and_patch(api, change):
    api.user.role = 'admin'
    row = SimpleNamespace(id=uuid4(), **MaterialCreate(**api.data).model_dump())
    api.materials.get.return_value = row
    response = await api.client.post('/api/v1/materials', json={**api.data, **change}, headers=api.headers)
    assert response.status_code == 422
    response = await api.client.patch('/api/v1/materials/' + str(row.id), json=change, headers=api.headers)
    assert response.status_code == 422
    api.materials.save.assert_not_awaited()


async def test_register_errors_and_role(api):
    data = {'full_name': 'Test Officer', 'email': 'new@example.com', 'password': 'valid-password'}
    response = await api.client.post('/api/v1/auth/register', json=data)
    assert response.status_code == 409
    response = await api.client.post('/api/v1/auth/register', json={**data, 'role': 'admin'})
    assert response.status_code == 422
    response = await api.client.post('/api/v1/auth/register', json={**data, 'password': 'short'})
    assert response.status_code == 422
    assert 'short' not in response.text
    api.users.by_email.return_value = None
    async def save(user):
        user.id = uuid4()
        return user
    api.users.save.side_effect = save
    response = await api.client.post('/api/v1/auth/register', json=data)
    assert response.status_code == 201
    assert response.json()['role'] == 'officer'
    assert 'password' not in response.text


async def test_login_and_invalid_users(api):
    for existing in (api.user, None):
        api.users.by_email.return_value = existing
        response = await api.client.post('/api/v1/auth/login', data={'username': 'officer@example.com', 'password': 'wrong'})
        assert response.status_code == 401
        assert response.json()['detail'] == 'Invalid email or password'
    response = await api.client.get('/api/v1/auth/me', headers={'Authorization': 'Bearer invalid'})
    assert response.status_code == 401
    api.user.is_active = False
    assert (await api.client.get('/api/v1/auth/me', headers=api.headers)).status_code == 401
    api.users.by_id.return_value = None
    assert (await api.client.get('/api/v1/auth/me', headers=api.headers)).status_code == 401


async def test_service_errors_hide_details(api):
    api.materials.list.side_effect = SQLAlchemyError('private database details')
    response = await api.client.get('/api/v1/materials', headers=api.headers)
    assert response.status_code == 500
    assert response.json() == {'detail': 'Database operation failed'}
    api.chat.reply.side_effect = Unavailable('AI assistant unavailable')
    response = await api.client.post('/api/v1/chat', json={'message': 'Stock?'}, headers=api.headers)
    assert response.status_code == 503
    api.knowledge.search.side_effect = Unavailable('Embedding service unavailable')
    response = await api.client.post('/api/v1/knowledge/search', json={'query': 'Policy?'}, headers=api.headers)
    assert response.status_code == 503


@pytest.mark.parametrize('role,status', [('admin', 200), ('officer', 403), (None, 401)])
async def test_mcp_role_check(api, monkeypatch, role, status):
    import app.mcp.auth as module
    from starlette.responses import JSONResponse
    session = AsyncMock()
    monkeypatch.setattr(module, 'session_factory', lambda: lambda: session)
    monkeypatch.setattr(module, 'UserRepository', lambda session: api.users)
    async def endpoint(scope, receive, send):
        await JSONResponse({'ok': True})(scope, receive, send)
    app = module.AdminMCP(endpoint)
    headers = api.headers if role else {}
    api.user.role = role
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        assert (await client.post('/mcp', headers=headers)).status_code == status
        response = await client.post('/mcp', headers={**api.headers, 'Origin': 'https://other.example'})
        assert response.status_code == 403


@pytest.mark.parametrize('path', ['/materials/not-a-uuid', '/materials?quality_status=invalid'])
async def test_invalid_route_values(api, path):
    response = await api.client.get('/api/v1' + path, headers=api.headers)
    assert response.status_code == 422


async def test_login_success_and_inactive_account(api):
    data = {'username': api.user.email, 'password': 'correct-password'}
    response = await api.client.post('/api/v1/auth/login', data=data)
    assert response.status_code == 200
    assert response.json()['token_type'] == 'bearer'
    assert 'hashed_password' not in response.text
    api.user.is_active = False
    response = await api.client.post('/api/v1/auth/login', data=data)
    assert response.status_code == 401


async def test_health_database_error(api):
    assert (await api.client.get('/api/v1/health')).status_code == 200
    api.session.execute.side_effect = SQLAlchemyError('private connection details')
    response = await api.client.get('/api/v1/health')
    assert response.status_code == 500
    assert response.json() == {'detail': 'Database operation failed'}


@pytest.mark.parametrize('kind', ['user', 'material'])
async def test_duplicate_commit_rolls_back(kind):
    from unittest.mock import Mock
    from sqlalchemy.exc import IntegrityError
    from app.core.errors import Conflict
    from app.modules.users.repositories import UserRepository
    from app.modules.materials.repositories import MaterialRepository
    session = AsyncMock()
    session.add = Mock()
    session.commit.side_effect = IntegrityError('statement', {}, Exception('duplicate'))
    repo = UserRepository(session) if kind == 'user' else MaterialRepository(session)
    with pytest.raises(Conflict):
        await repo.save(object())
    session.rollback.assert_awaited_once()


async def test_embedder_errors(monkeypatch):
    import embedder.main as module
    from pydantic import SecretStr
    monkeypatch.setattr(module.app.state, 'settings', SimpleNamespace(
        embedding_token=SecretStr('test-token'), gemini_api_key=SecretStr('fake'),
        embedding_model='test-model'), raising=False)
    provider = AsyncMock(side_effect=Unavailable('private provider details'))
    monkeypatch.setattr(module, 'google_embed', provider)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=module.app), base_url='http://test') as client:
        response = await client.post('/embed', json={'text': 'Policy'})
        assert response.status_code == 401
        provider.assert_not_awaited()
        response = await client.post('/embed', json={'text': 'Policy'},
                                     headers={'Authorization': 'Bearer test-token'})
        assert response.status_code == 503
        assert response.json() == {'detail': 'Embedding provider unavailable'}
