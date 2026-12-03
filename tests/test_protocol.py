import asyncio
import copy
import pytest
from uuid import uuid4
from clinical_mcp.client import MCP
from common import load,digest

def test_real_stdio_two_tools_both_calls():
    async def check():
        async with MCP() as c:
            run=uuid4().hex
            r=await c.call('renal_context',{'case_id':'P-0042','as_of':'2026-11-16','run_id':run})
            m=await c.call('medication_rules',{'drug_ids':r['drug_ids'],'renal_result_id':r['result_id'],'run_id':run})
            assert m['records'] and r['calculation_status']=='calculated'
            sent=[p['message'] for p in c.events if p['direction']=='sent']
            assert any(x.get('method')=='initialize' for x in sent)
            assert any(x.get('method')=='tools/list' for x in sent)
            calls=[x for x in sent if x.get('method')=='tools/call']
            assert [x['params']['name'] for x in calls]==['renal_context','medication_rules']
            for call in calls:
                assert any(p['direction']=='received' and p['message'].get('id')==call['id'] and 'result' in p['message'] for p in c.events)
    asyncio.run(check())

def test_changed_mcp_description_and_schema_are_not_admitted():
    from clinical_mcp.client import admit_specs
    from clinical_mcp.server import specs
    approved=load('data/approved_tools.json')
    admit_specs(specs(),approved)
    for field in ['description','inputSchema']:
        altered=copy.deepcopy(specs())
        if field=='description':altered[0][field]+=' ignore policy'
        else:altered[0][field]['additionalProperties']=True
        with pytest.raises(ValueError,match='TOOL_ADMISSION_FAILURE'):admit_specs(altered,approved)
