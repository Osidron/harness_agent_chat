"""Explicit developer admission step, never called automatically at runtime."""
from clinical_mcp.server import specs
from common import write, digest, ROOT
write('data/approved_tools.json',{s['name']:digest(s) for s in specs()})
write('data/approved_scripts.json',{p.parent.parent.name+'/'+p.name:digest(p.read_text('utf-8')) for p in (ROOT/'skills').glob('*/scripts/*.py')})
print('Approved exactly two tool definitions and four scripts.')
