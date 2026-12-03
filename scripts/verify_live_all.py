import asyncio,shutil
from common import ROOT
from scripts.evaluate import main as seven
from scripts.extended_live import main as extended
async def main():
    previous=ROOT/'eval/results-live.json'
    if previous.exists():shutil.copyfile(previous,ROOT/'eval/results-live-before-relevance.json')
    await seven(True)
    await extended()
if __name__=='__main__':asyncio.run(main())
