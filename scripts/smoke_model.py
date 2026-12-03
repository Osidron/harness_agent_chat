import asyncio,time
from common import write
from harness.model import LocalLLM
async def main():
    llm=LocalLLM();start=time.monotonic()
    reply=await llm([{'role':'system','content':'Верни JSON с final: record_ids=[], evidence_refs=[], open_questions=[].'},{'role':'user','content':'Проверка соединения'}],30)
    result={'status':'pass','model':llm.config['MODEL_ID'],'base_url':llm.config['MODEL_BASE_URL'],'elapsed_seconds':time.monotonic()-start,'reply':reply,'usage':llm.usage}
    write('eval/model-smoke.json',result)
    print(result)
if __name__=='__main__':asyncio.run(main())
