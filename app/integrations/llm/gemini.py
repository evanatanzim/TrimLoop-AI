import httpx
from app.core.errors import Unavailable


class GeminiProvider:
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model.removeprefix('models/')

    async def reply(self, system, history, message, declarations, run_tool):
        contents = [{'role': 'user' if item.role == 'user' else 'model',
                     'parts': [{'text': item.content}]} for item in history]
        contents.append({'role': 'user', 'parts': [{'text': message}]})
        calls = []
        policy_missing = False
        url = 'https://generativelanguage.googleapis.com/v1beta/models/' + self.model + ':generateContent'
        async with httpx.AsyncClient(timeout=60) as client:
            for round_number in range(6):
                body = {'systemInstruction': {'parts': [{'text': system}]}, 'contents': contents,
                        'tools': [{'functionDeclarations': declarations}],
                        'toolConfig': {'functionCallingConfig': {'mode': 'AUTO' if round_number < 5 else 'NONE'}}}
                try:
                    response = await client.post(url, json=body, headers={'x-goog-api-key': self.api_key})
                    response.raise_for_status()
                    content = response.json()['candidates'][0]['content']
                    parts = content['parts']
                except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
                    raise Unavailable('AI assistant unavailable. Check the API key, model and quota.') from None
                functions = [part['functionCall'] for part in parts if 'functionCall' in part]
                if not functions:
                    text = '\n'.join(part['text'] for part in parts if 'text' in part and not part.get('thought')).strip()
                    if policy_missing:
                        text = 'No relevant policy was found in the knowledge base. Confirm restrictions with your manager.\n\n' + text
                    if not text:
                        raise Unavailable('AI assistant returned no answer')
                    return {'reply': text, 'tool_calls': calls}
                if round_number == 5:
                    break
                # Keep the original model parts, including thought signatures.
                contents.append(content)
                results = []
                for function in functions[:8]:
                    name = function['name']
                    result = await run_tool(name, function.get('args', {}))
                    calls.append(name)
                    if name == 'search_reuse_policies' and result.get('found') is False:
                        policy_missing = True
                    function_response = {'name': name, 'response': {'result': result}}
                    if function.get('id'):
                        function_response['id'] = function['id']
                    results.append({'functionResponse': function_response})
                if len(functions) > 8:
                    raise Unavailable('Too many tool calls. Ask a narrower question.')
                contents.append({'role': 'user', 'parts': results})
        return {'reply': 'The tool limit was reached. Please ask a narrower question.', 'tool_calls': calls}
