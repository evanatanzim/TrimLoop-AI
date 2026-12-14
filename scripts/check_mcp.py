"""Exercise HTTP or stdio MCP after local setup. Never print the login token."""
import asyncio
import argparse
import os
from getpass import getpass
import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


async def exercise(session):
    await session.initialize()
    tools = await session.list_tools()
    print('Tools:', [tool.name for tool in tools.tools])
    templates = await session.list_resource_templates()
    print('Resource templates:', [item.uriTemplate for item in templates.resourceTemplates])
    prompts = await session.list_prompts()
    print('Prompts:', [prompt.name for prompt in prompts.prompts])
    result = await session.call_tool('calculate_purchase_shortfall', arguments={
        'category':'button','specification':'18L','colour':'black','unit':'pcs','required_quantity':10000,'purchase_unit_price':2.5})
    if result.isError:
        raise RuntimeError('MCP tool returned an error')
    print('Tool result:', result.content)
    print('Resource:', (await session.read_resource('trimloop://materials/BTN-001')).contents)
    print('Prompt:', (await session.get_prompt('prepare_procurement_review', arguments={
        'category':'button','specification':'18L','colour':'black','unit':'pcs','quantity':'10000'})).messages)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--stdio', action='store_true')
    args = parser.parse_args()
    if args.stdio:
        params = StdioServerParameters(command='uv', args=['run', '--no-sync', 'python', '-m', 'app.mcp.server'], env=dict(os.environ))
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await exercise(session)
    else:
        email = input('Admin email: ')
        password = getpass('Admin password: ')
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(args.url.rstrip('/') + '/api/v1/auth/login', data={'username':email,'password':password})
            response.raise_for_status()
            token = response.json()['access_token']
        async with streamablehttp_client(args.url.rstrip('/') + '/mcp', headers={'Authorization':'Bearer '+token}) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await exercise(session)


if __name__ == '__main__':
    asyncio.run(main())
