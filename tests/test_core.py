from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
from datetime import datetime, timedelta, timezone
import jwt
import pytest
from pydantic import ValidationError
from app.core.config import Settings, get_settings
from app.core.security import hash_password, verify_password, create_token, token_user_id
from app.core.errors import Unauthorized
from app.modules.materials.schemas import MaterialCreate, PurchaseRequest
from app.modules.materials.reuse import estimate, exclusion_reason, format_number
from app.modules.materials.services import MaterialService
from app.modules.users.services import UserService
from app.modules.chat.tools import ToolRunner
from app.integrations.llm.gemini import GeminiProvider


def material(**changes):
    values = {'quantity': Decimal('12000'), 'quality_status': 'approved', 'ownership': 'factory',
              'restriction': 'allowed', 'category': 'button', 'buyer': ''}
    return SimpleNamespace(**{**values, **changes})


def test_shortfall():
    result = estimate([material()], Decimal('15000'), Decimal('2.50'))
    assert Decimal(result['potential_reuse']) == 12000
    assert Decimal(result['purchase_shortfall']) == 3000
    assert Decimal(result['potential_avoided_cost_bdt']) == 30000


@pytest.mark.parametrize('change', [{'quality_status':'pending'}, {'ownership':'buyer'}, {'ownership':'unknown'},
    {'restriction':'unknown'}, {'restriction':'restricted'}, {'category':'label'}, {'buyer':'Buyer A'}])
def test_exclusion(change):
    lot = material(**change)
    assert exclusion_reason(lot)
    assert Decimal(estimate([lot], Decimal(500))['potential_reuse']) == 0


def test_no_price():
    assert estimate([material()], Decimal(10))['potential_avoided_cost_bdt'] is None


@pytest.mark.parametrize('value,expected', [('12000.000', '12000'), ('2.50', '2.5'),
    ('0.000', '0'), ('0.125', '0.125'), ('30000.00000', '30000')])
def test_number_format(value, expected):
    assert format_number(Decimal(value)) == expected


def test_shortfall_keeps_decimal_precision():
    result = estimate([material(quantity=Decimal('1.125'))], Decimal('2'), Decimal('2.50'))
    assert result['potential_reuse'] == '1.125'
    assert result['potential_avoided_cost_bdt'] == '2.8125'
    assert result['estimated_purchase_cost_bdt'] == '2.1875'


def test_request_validation():
    with pytest.raises(ValidationError):
        PurchaseRequest(category='button', specification='18L', colour='black', unit='pcs', required_quantity=-1)
    with pytest.raises(ValidationError):
        PurchaseRequest(category='button', specification='18L', colour='black', unit='pcs', required_quantity=1.5)


def test_material_validation():
    with pytest.raises(ValidationError):
        MaterialCreate(material_code='A', name='Button', category='button', specification='18L', colour='black',
                       quantity=-1, unit='pcs', unit_cost=2, warehouse_location='Rack 1')


@pytest.fixture
def settings(monkeypatch):
    for key, value in {'DATABASE_URL':'postgresql://localhost/example', 'JWT_SECRET':'x'*32,
                       'GEMINI_API_KEY':'fake-test-key', 'EMBEDDING_TOKEN':'y'*32}.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()


def test_secrets_required(settings, monkeypatch):
    monkeypatch.setenv('JWT_SECRET','')
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_password():
    hashed = hash_password('sample-password')
    assert hashed != 'sample-password'
    assert verify_password('sample-password', hashed)
    assert not verify_password('incorrect', hashed)


def test_token(settings):
    uid = uuid4()
    token = create_token(uid)
    assert token_user_id(token) == uid
    with pytest.raises(Unauthorized):
        token_user_id(token + 'x')
    now = datetime.now(timezone.utc)
    expired = jwt.encode({'sub':str(uid),'iat':now-timedelta(hours=1),'exp':now-timedelta(minutes=1)}, 'x'*32, algorithm='HS256')
    with pytest.raises(Unauthorized):
        token_user_id(expired)


async def test_service_shortfall():
    class Repo:
        async def matching(self, match):
            assert match.specification == '18L'
            return [material(), material(quality_status='pending')]
    request = PurchaseRequest(category='button', specification='18L', colour='black', unit='pcs', required_quantity=15000)
    result = await MaterialService(Repo()).shortfall(request)
    assert Decimal(result['purchase_shortfall']) == 3000


async def test_login_error_same(settings):
    class Repo:
        async def by_email(self, email):
            return SimpleNamespace(id=uuid4(), is_active=True, hashed_password=hash_password('correct-password')) if email == 'exists@example.com' else None
    service = UserService(Repo())
    for email in ('exists@example.com', 'missing@example.com'):
        with pytest.raises(Unauthorized, match='Invalid email or password'):
            await service.login(email, 'wrong-password')


async def test_tools_bad_input():
    runner = ToolRunner(None, None)
    assert 'error' in await runner.run('calculate_purchase_shortfall', {})
    assert 'error' in await runner.run('unknown', {})


async def test_gemini_tool_loop(monkeypatch):
    import app.integrations.llm.gemini as module
    bodies = []
    called = []
    class Response:
        def raise_for_status(self): pass
        def json(self):
            if len(bodies) == 1:
                return {'candidates':[{'content':{'role':'model','parts':[{'functionCall':{'name':'search_reuse_policies','args':{'query':'unknown'}},'thoughtSignature':'signature'}]}}]}
            return {'candidates':[{'content':{'role':'model','parts':[{'text':'Ask the manager.'}]}}]}
    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self, url, json, headers):
            import copy
            bodies.append(copy.deepcopy(json))
            return Response()
    async def tool(name, args):
        called.append(name)
        return {'found':False,'chunks':[]}
    monkeypatch.setattr(module.httpx,'AsyncClient',Client)
    result = await GeminiProvider('test','test-model').reply('system', [], 'question', [], tool)
    assert called == ['search_reuse_policies']
    assert 'No relevant policy' in result['reply']
    assert bodies[1]['contents'][1]['parts'][0]['thoughtSignature'] == 'signature'
    assert bodies[1]['contents'][2]['parts'][0]['functionResponse']['response']['result']['found'] is False
