"""Exactly two tools; official MCP SDK 2.3.0 stdio transport."""
import asyncio
import json
import mcp_types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from .models import RenalArgs, RulesArgs
from .logic import renal_context, medication_rules

MODELS = {'renal_context': RenalArgs, 'medication_rules': RulesArgs}
DESCRIPTIONS = {'renal_context': 'Синтетический случай, назначения и расчет CKD-EPI 2021 без диагноза.', 'medication_rules': 'Точные действующие записи и строки таблиц зафиксированных инструкций; пробелы покрытия.'}
def specs():
    return [{'name': n, 'description': DESCRIPTIONS[n], 'inputSchema': m.model_json_schema()} for n,m in MODELS.items()]

def create_server():
    renal_results = {}
    async def listing(ctx, params):
        return types.ListToolsResult(tools=[types.Tool(name=s['name'], description=s['description'], input_schema=s['inputSchema']) for s in specs()])
    async def calling(ctx, params):
        try:
            if params.name not in MODELS: raise ValueError('UNKNOWN_TOOL')
            args = MODELS[params.name].model_validate(params.arguments or {}).model_dump()
            if params.name == 'renal_context':
                result = renal_context(args); renal_results[result['result_id']] = result
            else: result = medication_rules(args, renal_results)
            return types.CallToolResult(content=[types.TextContent(type='text', text=json.dumps(result, ensure_ascii=False))])
        except Exception as e:
            return types.CallToolResult(is_error=True, content=[types.TextContent(type='text', text=json.dumps({'error': 'INVALID_ARGUMENTS', 'error_type': type(e).__name__}))])
    return Server('drug-safety-mcp', version='1.0.0', on_list_tools=listing, on_call_tool=calling)

async def main():
    server=create_server()
    async with stdio_server() as (r,w): await server.run(r,w,server.create_initialization_options())
if __name__ == '__main__': asyncio.run(main())
