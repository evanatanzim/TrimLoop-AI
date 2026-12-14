import json
from decimal import Decimal
from typing import Literal
from mcp.server.fastmcp import FastMCP
from app.core.config import get_settings
from app.db.session import session_factory
from app.modules.materials.repositories import MaterialRepository
from app.modules.materials.services import MaterialService
from app.modules.materials.schemas import MaterialRead
from app.modules.knowledge.repositories import KnowledgeRepository
from app.modules.knowledge.services import KnowledgeService
from app.modules.chat.tools import ToolRunner
from app.core.errors import AppError

# Stateless HTTP avoids keeping a separate session alive for every external client.
mcp = FastMCP('TrimLoop AI', host='0.0.0.0', stateless_http=True, json_response=True, streamable_http_path='/mcp')


async def call_tool(name, args):
    async with session_factory()() as session:
        runner = ToolRunner(MaterialService(MaterialRepository(session)), KnowledgeService(KnowledgeRepository(session)))
        return await runner.run(name, args)


@mcp.tool()
async def find_reusable_materials(category: str, specification: str, colour: str,
                                  unit: Literal['pcs', 'metre', 'cone']):
    """Find matching material lots and reuse eligibility."""
    return await call_tool('find_reusable_materials', {'category': category, 'specification': specification,
                                                       'colour': colour, 'unit': unit})


@mcp.tool()
async def calculate_purchase_shortfall(category: str, specification: str, colour: str,
                                       unit: Literal['pcs', 'metre', 'cone'], required_quantity: Decimal,
                                       purchase_unit_price: Decimal | None = None):
    """Calculate possible reuse and remaining purchase need; this does not release stock."""
    return await call_tool('calculate_purchase_shortfall', {'category': category, 'specification': specification,
        'colour': colour, 'unit': unit, 'required_quantity': required_quantity, 'purchase_unit_price': purchase_unit_price})


@mcp.tool()
async def search_reuse_policies(query: str):
    """Search the fictional factory knowledge base."""
    return await call_tool('search_reuse_policies', {'query': query})


@mcp.resource('trimloop://materials/{material_code}')
async def material_resource(material_code: str) -> str:
    async with session_factory()() as session:
        try:
            row = await MaterialService(MaterialRepository(session)).by_code(material_code)
            return MaterialRead.model_validate(row).model_dump_json()
        except AppError as error:
            return json.dumps({'error': str(error)})


@mcp.prompt()
def prepare_procurement_review(category: str, specification: str, colour: str, unit: str, quantity: str) -> str:
    return (f'Review {quantity} {unit} of {colour} {category}, specification {specification}. '
            'Use inventory matching, shortfall and policy tools. Cite policy sources. '
            'Do not approve or issue stock. State any missing information.')


if __name__ == '__main__':
    get_settings()
    mcp.run(transport='stdio')
