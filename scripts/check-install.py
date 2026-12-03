#!/usr/bin/env python3
"""Check an installed MCP entry without submitting a job or inventing a verifier."""
import argparse
import asyncio
from contextlib import AsyncExitStack
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'mcp'))


async def check(args, stderr):
    from mcp import ClientSession, StdioServerParameters
    from mcp_test_session import check_discovery
    async with AsyncExitStack() as stack:
        if args.transport == 'stdio':
            from mcp.client.stdio import stdio_client
            read, write = await stack.enter_async_context(stdio_client(
                StdioServerParameters(command=sys.executable, args=[str(ROOT / 'mcp/stdio_service.py')], cwd=str(ROOT), env=dict(os.environ)),
                errlog=stderr))
        else:
            from mcp.client.streamable_http import streamablehttp_client
            token = os.environ.get('MCP_AUTH_TOKEN')
            headers = {'Authorization': 'Bearer ' + token} if token else None
            read, write, _ = await stack.enter_async_context(streamablehttp_client(args.url, headers=headers))
        async with ClientSession(read, write) as session:
            version, tools = await check_discovery(session)
            result = await session.call_tool('openmc_environment', {})
            if result.isError or not isinstance(result.structuredContent, dict):
                raise ValueError('openmc_environment检查失败；查看服务日志，未提交作业')
            env = result.structuredContent
            checks = {key: bool(env.get(key)) for key in ('api_available', 'executable_available', 'openmc_version_matches')}
            checks['expected_workspace'] = args.expect_workspace is None or env.get('workspace') == args.expect_workspace
            return {'state': 'passed' if all(checks.values()) else 'failed', 'transport': args.transport,
                    'package_version': version, 'tool_count': len(tools), 'checks': checks,
                    'storage': env.get('storage', {'workspace': env.get('workspace')}),
                    'job_submitted': False, 'host_connection_verified': False,
                    'scope': 'direct_MCP_discovery_and_runtime; host_registration_and_physics_not_tested'}


def save(path, value):
    fd, name = tempfile.mkstemp(prefix='.check-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--transport', choices=('stdio', 'http'), required=True)
    parser.add_argument('--url', help='HTTP实际MCP地址；令牌只从MCP_AUTH_TOKEN读取')
    parser.add_argument('--expect-workspace', help='可选：应由服务器实际采用的完整目录；远程路径不按客户端解析')
    parser.add_argument('--timeout', type=float, default=120)
    args = parser.parse_args()
    if args.timeout <= 0 or not __import__('math').isfinite(args.timeout):
        parser.error('--timeout须为正有限秒数')
    if args.transport == 'http':
        url = urlsplit(args.url or '')
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment:
            parser.error('HTTP须提供不含凭据、query或fragment的--url；使用MCP_AUTH_TOKEN传递令牌')
    elif args.url:
        parser.error('stdio不使用--url')
    from storage_layout import checks_directory
    directory = checks_directory(ROOT)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / (args.transport + '.lock')).open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(2, '同一接入方式已有检查运行；等待结束后重试。\n')
        with (directory / (args.transport + '.stderr.log')).open('w', encoding='utf-8') as stderr:
            os.chmod(stderr.name, 0o600)
            try:
                result = asyncio.run(asyncio.wait_for(check(args, stderr), args.timeout))
            except Exception as error:
                from mcp_test_session import error_text
                message = error_text(error)
                token = os.environ.get('MCP_AUTH_TOKEN')
                if token:
                    message = message.replace(token, '[redacted]')
                result = {'state': 'failed', 'transport': args.transport, 'error': message,
                          'job_submitted': False, 'host_connection_verified': False}
        report = directory / (args.transport + '.json')
        result.update(installation=str(ROOT), checked_at=datetime.now(timezone.utc).isoformat())
        save(report, result)
        print(json.dumps({'state': result['state'], 'report': str(report),
                          'workspace': result.get('storage', {}).get('workspace'), 'job_submitted': False}, ensure_ascii=False))
        return 0 if result['state'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
