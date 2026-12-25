"""Local-only TCP relay to the existing Keycloak container."""
import asyncio,os,ipaddress
async def pipe(reader,writer):
    while True:
        chunk=await reader.read(65536)
        if not chunk:break
        writer.write(chunk)
        await writer.drain()
    if writer.can_write_eof():writer.write_eof()
async def accept(r,w):
    back=None
    try:
        server,back=await asyncio.wait_for(asyncio.open_connection(str(ipaddress.IPv4Address(os.environ['KC_TARGET'])),8080),5)
        await asyncio.wait_for(asyncio.gather(pipe(r,back),pipe(server,w)),180)
    except (OSError,asyncio.TimeoutError):pass
    finally:
        w.close()
        if back:back.close()
async def main():
    server=await asyncio.start_server(accept,'127.0.0.1',18180)
    async with server:await server.serve_forever()
asyncio.run(main())
