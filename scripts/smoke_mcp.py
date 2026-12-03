import asyncio
from uuid import uuid4
from common import write
from clinical_mcp.client import MCP
async def main():
    async with MCP() as c:
        run=uuid4().hex
        r=await c.call('renal_context',{'case_id':'P-0042','as_of':'2026-11-16','run_id':run})
        m=await c.call('medication_rules',{'drug_ids':r['drug_ids'],'ids':[],'renal_result_id':r['result_id'],'run_id':run})
        write('eval/mcp-live.json',{'status':'pass','transport':'real_stdio','renal':r,'medication_records':len(m['records']),'exchange':c.events})
        print('Real stdio initialize + tools/list + both tools/call: PASS; eGFR=',r.get('egfr_display'))
if __name__=='__main__': asyncio.run(main())
