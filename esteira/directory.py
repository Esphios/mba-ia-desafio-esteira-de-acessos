"""Only MCP knows the directory. No direct directory-file access."""
import json
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class Directory:
    def __init__(self, url):
        self.url = url

    async def call(self, tool, **args):
        async with httpx.AsyncClient(timeout=30, trust_env=False) as http:
            async with streamable_http_client(self.url, http_client=http) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool, args)
                    if result.isError:
                        raise RuntimeError('Directory MCP tool failed')
                    if result.structuredContent is not None:
                        return result.structuredContent
                    return json.loads(''.join(c.text for c in result.content if c.type == 'text'))
