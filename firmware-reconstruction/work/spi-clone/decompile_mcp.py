import asyncio
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    project = Path(__file__).resolve().parent
    server = StdioServerParameters(
        command=str(Path.home() / ".local/bin/ghidra-mcp"),
        args=[
            "--headless", "--binary", str(project / "r4-payload.bin"),
            "--project", str(project), "--project-name", "SpiClone",
            "--extension-jar", str(project / "GhidraMCP.jar"),
            "--ghidra-install-dir", "/opt/ghidra", "--no-analyze", "--discard",
            "--ready-timeout", "90",
        ],
        env={**os.environ, "JAVA_HOME": "/usr/lib/jvm/java-27-openjdk"},
    )
    chunks = []
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            for address in (0x0E39, 0x2531, 0x42B1, 0x42B8, 0x457B, 0x128DB, 0x12D30):
                result = await client.call_tool(
                    "decompile_function_by_address", {"address": f"{address:06x}"}
                )
                if result.isError:
                    raise RuntimeError(result.content)
                chunks.append(f"/* Payload address 0x{address:06x} */\n")
                chunks.extend(item.text for item in result.content if item.type == "text")
                print(f"Decompiled 0x{address:06x}", flush=True)
    output = project.parent.parent / "outputs/asix-spi-decompiled.c"
    output.write_text("\n\n".join(chunks) + "\n")


asyncio.run(main())
