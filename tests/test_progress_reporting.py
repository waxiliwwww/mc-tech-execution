"""Request isolation and real stdio stage delivery, without a model or solver."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'mcp'))
from adapters import ToolExecutionError
from progress_reporting import execute_with_progress, report_progress

def definition(function):
    return {'name':'stage_test','function':function,'inputSchema':{'type':'object'},'outputSchema':{'type':'object'}}

class Collector:
    def __init__(self,broken=False):self.events=[];self.broken=broken
    async def send_progress_notification(self,token,progress,**fields):
        if self.broken:raise ConnectionError('observer disconnected')
        self.events.append((token,progress,fields['message']))

class ProgressReporting(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_sync_calls_keep_their_own_observers(self):
        def work(label):
            report_progress('准备'+label);report_progress('完成'+label)
            return {'label':label}
        a,b=Collector(),Collector()
        results=await asyncio.gather(execute_with_progress(definition(work),{'label':'A'},a,'a'),
                                     execute_with_progress(definition(work),{'label':'B'},b,'b'))
        self.assertEqual(results,[{'label':'A'},{'label':'B'}])
        self.assertEqual(a.events,[('a',1,'准备A'),('a',2,'完成A')])
        self.assertEqual(b.events,[('b',1,'准备B'),('b',2,'完成B')])

    async def test_observer_failure_does_not_replay_or_fail_business_action(self):
        actions=[]
        def work():
            actions.append('executed');report_progress('已保存')
            return {'saved':True}
        self.assertEqual(await execute_with_progress(definition(work),{},Collector(True),'p'),{'saved':True})
        self.assertEqual(actions,['executed'])

    async def test_business_failure_retains_stages_and_original_failure(self):
        def work():
            report_progress('正在生成报告')
            raise ToolExecutionError('报告生成失败')
        collector=Collector()
        with self.assertRaisesRegex(ToolExecutionError,'报告生成失败'):
            await execute_with_progress(definition(work),{},collector,'p')
        self.assertEqual(collector.events,[('p',1,'正在生成报告')])

    async def test_real_stdio_sends_stage_before_business_can_finish(self):
        with tempfile.TemporaryDirectory(prefix='mc-stage-') as directory:
            directory=Path(directory);marker=directory/'observed';program=directory/'server.py'
            program.write_text('''import sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import server,stdio_service
from progress_reporting import report_progress
from adapters import ToolExecutionError
def stage(marker,wait):
 report_progress('正在准备模型')
 if wait:
  end=time.monotonic()+4
  while not Path(marker).exists() and time.monotonic()<end:time.sleep(.01)
  if not Path(marker).exists():raise ToolExecutionError('客户端未收到中间进度')
 report_progress('正在生成报告')
 return {'done':True}
server.TOOLS=[{'name':'stage','description':'stage delivery fixture','function':stage,'inputSchema':{'type':'object','properties':{'marker':{'type':'string'},'wait':{'type':'boolean'}},'required':['marker','wait']},'outputSchema':{'type':'object'}}]
raise SystemExit(stdio_service.main())
''',encoding='utf-8')
            personal=directory/'personal.json';personal.write_text(json.dumps({'log_directory':str(directory/'logs'),'workspace':str(directory/'workspace')}),encoding='utf-8')
            params=StdioServerParameters(command=sys.executable,args=[str(program),str(ROOT/'mcp')],env={**os.environ,'MC_PERSONAL_CONFIG':str(personal)})
            with (directory/'stderr.log').open('w',encoding='utf-8') as error_log:
              async with stdio_client(params,errlog=error_log) as (read,write):
                async with ClientSession(read,write) as session:
                    await session.initialize();events=[]
                    async def progress(value,total,message):
                        events.append((value,total,message))
                        if len(events)==1:marker.write_text('received',encoding='utf-8')
                    result=await session.call_tool('stage',{'marker':str(marker),'wait':True},progress_callback=progress)
                    self.assertFalse(result.isError,str(result))
                    self.assertEqual(result.structuredContent,{'done':True})
                    self.assertEqual(events,[(1,None,'正在准备模型'),(2,None,'正在生成报告')])
                    # A legacy client that requests no progress gets the same result.
                    legacy=await session.call_tool('stage',{'marker':str(marker),'wait':False})
                    self.assertFalse(legacy.isError);self.assertEqual(legacy.structuredContent,{'done':True})
