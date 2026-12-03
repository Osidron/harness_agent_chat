"""Observed real SDK streams; no reconstructed protocol transcript."""
import asyncio
from contextlib import AsyncExitStack
import json, os, sys
from datetime import timedelta
import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from common import ROOT, load, digest
from harness.hooks import sanitize

def admit_specs(actual,approved):
    if {t['name']:digest(t) for t in actual}!=approved:raise ValueError('TOOL_ADMISSION_FAILURE')

class Observed:
    def __init__(self, stream, direction, events): self.stream, self.direction, self.events = stream, direction, events
    def __getattr__(self, key): return getattr(self.stream, key)
    def record(self, item):
        if not isinstance(item, Exception): self.events.append(sanitize({'direction': self.direction, 'message': item.message.model_dump(by_alias=True, mode='json', exclude_unset=True)}))
    async def send(self, item):
        await self.stream.send(item); self.record(item)
    async def receive(self):
        item = await self.stream.receive(); self.record(item); return item
    def __aiter__(self): return self
    async def __anext__(self):
        try: return await self.receive()
        except anyio.EndOfStream: raise StopAsyncIteration
    async def __aenter__(self): await self.stream.__aenter__(); return self
    async def __aexit__(self, *a): return await self.stream.__aexit__(*a)

class MCP:
    def __init__(self): self.events = []; self.stack = AsyncExitStack()
    async def __aenter__(self):
        try:
            env = {k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP'}}
            env['PYTHONIOENCODING'] = 'utf-8'
            r,w = await self.stack.enter_async_context(stdio_client(StdioServerParameters(command=sys.executable, args=['-m','clinical_mcp.server'], cwd=str(ROOT), env=env)))
            self.session = await self.stack.enter_async_context(ClientSession(Observed(r,'received',self.events), Observed(w,'sent',self.events)))
            with anyio.fail_after(10):
                await self.session.initialize()
                listed = await self.session.list_tools()
                actual = [{'name':t.name,'description':t.description,'inputSchema':t.input_schema} for t in listed.tools]
                approved = load('data/approved_tools.json')
                admit_specs(actual,approved)
            return self
        except BaseException:
            await self.stack.aclose(); raise
    async def call(self, name, args):
        if name not in {'renal_context','medication_rules'}: raise ValueError('UNKNOWN_TOOL')
        with anyio.fail_after(10):
            result = await self.session.call_tool(name,args)
        if result.is_error: raise ValueError('MCP_TOOL_ERROR')
        payload = json.loads(result.content[0].text)
        if payload.get('run_id') != args['run_id'] or not payload.get('result_id'): raise ValueError('invalid MCP result binding')
        return sanitize(payload)
    async def __aexit__(self,*args): return await self.stack.__aexit__(*args)
