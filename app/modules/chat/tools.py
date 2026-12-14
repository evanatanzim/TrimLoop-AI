from pydantic import ValidationError
from app.core.errors import AppError
from app.modules.materials.schemas import MaterialMatch, PurchaseRequest
from app.modules.knowledge.schemas import SearchRequest

MATCH_PROPERTIES = {
    'category': {'type': 'STRING', 'description': 'Material category, e.g. button'},
    'specification': {'type': 'STRING', 'description': 'Exact recorded specification, e.g. 18L'},
    'colour': {'type': 'STRING', 'description': 'Exact colour'},
    'unit': {'type': 'STRING', 'enum': ['pcs', 'metre', 'cone']},
}
MATCH_REQUIRED = list(MATCH_PROPERTIES)
TOOLS = [
    {'name': 'find_reusable_materials', 'description': 'Find exact matching inventory and eligibility reasons.',
     'parameters': {'type': 'OBJECT', 'properties': MATCH_PROPERTIES, 'required': MATCH_REQUIRED}},
    {'name': 'calculate_purchase_shortfall', 'description': 'Calculate reusable quantity and remaining purchase need from inventory. Price optional.',
     'parameters': {'type': 'OBJECT', 'properties': {**MATCH_PROPERTIES,
         'required_quantity': {'type': 'NUMBER'}, 'purchase_unit_price': {'type': 'NUMBER', 'description': 'Current new purchase rate in BDT, if provided'}},
         'required': MATCH_REQUIRED + ['required_quantity']}},
    {'name': 'search_reuse_policies', 'description': 'Retrieve sample factory policy chunks by question.',
     'parameters': {'type': 'OBJECT', 'properties': {'query': {'type': 'STRING'}}, 'required': ['query']}},
]


class ToolRunner:
    def __init__(self, materials, knowledge):
        self.materials = materials
        self.knowledge = knowledge

    async def run(self, name, args):
        try:
            if name == 'find_reusable_materials':
                data = MaterialMatch.model_validate(args)
                return await self.materials.find_reusable(data)
            if name == 'calculate_purchase_shortfall':
                data = PurchaseRequest.model_validate(args)
                return await self.materials.shortfall(data)
            if name == 'search_reuse_policies':
                data = SearchRequest.model_validate(args)
                return await self.knowledge.search(data.query)
            return {'error': 'Unknown tool'}
        except ValidationError:
            return {'error': 'Invalid or missing tool arguments; ask the user for exact details.'}
        except AppError as error:
            return {'error': str(error)}
