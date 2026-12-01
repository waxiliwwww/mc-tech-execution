"""Non-UTF-8 host locale must not break the shipped contract or Unicode receipts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

class TransferEncoding(unittest.TestCase):
    def test_real_stdio_roundtrip_and_receipt_resume_with_non_utf8_locale(self):
        with tempfile.TemporaryDirectory(prefix='mc-encoding-') as temp:
            directory=Path(temp)
            code=r'''
import asyncio,argparse,json,locale,os,sys
from pathlib import Path
root=Path(sys.argv[1]);directory=Path(sys.argv[2]);sys.path.insert(0,str(root/'mcp'))
import host_transfer as host
assert 'utf' not in locale.getpreferredencoding(False).lower(),locale.getpreferredencoding(False)
async def run():
 personal=directory/'personal.json';personal.write_text(json.dumps({'workspace':str(directory/'workspace'),'log_directory':str(directory/'logs')}),encoding='utf-8')
 params={'command':sys.executable,'args':[str(root/'mcp/stdio_service.py')],'cwd':str(root),'env':{**os.environ,'MC_PERSONAL_CONFIG':str(personal),'LC_ALL':'C.UTF-8','PYTHONUTF8':'1'}}
 source=directory/'source.txt';source.write_bytes('download \u4e2d\u6587'.encode('utf-8'))
 upload=argparse.Namespace(file=str(source),archive=False,receipt=None,mcp_url='owned-stdio')
 target=directory/'download.txt';args=argparse.Namespace(transfer_id=None,kind='upload',identifier=None,paths=[],output=str(target),receipt=None,mcp_url='owned-stdio')
 async with host.client(None,params) as call:
  uploaded=await host.upload(call,upload);args.identifier=uploaded['transfer_id'];args.paths=[uploaded['file_path']]
  done=await host.download(call,args)
  rp=Path(done['receipt']);stored=json.loads(rp.read_text(encoding='utf-8'));stored['note']='\u4e2d\u6587\u56de\u6267';host.save(rp,stored)
  resumed=await host.download(call,args)
  assert resumed['local_file_verified']
  verified=host.verify_download_receipt(argparse.Namespace(receipt=str(rp)))
  assert verified['local_file_verified'] and target.read_bytes()==source.read_bytes()
  # Upload reuse reads its existing persistent request before any transfer action.
  await host.upload(call,upload)
 print(json.dumps({'passed':True,'locale':locale.getpreferredencoding(False)}))
asyncio.run(run())
'''
            env={**os.environ,'LC_ALL':'C','LANG':'C','PYTHONCOERCECLOCALE':'0','PYTHONUTF8':'0','PYTHONIOENCODING':'utf-8'}
            run=subprocess.run([sys.executable,'-X','utf8=0','-c',code,str(ROOT),str(directory)],env=env,capture_output=True,text=True,encoding='utf-8',timeout=45)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertTrue(json.loads(run.stdout)['passed'])
