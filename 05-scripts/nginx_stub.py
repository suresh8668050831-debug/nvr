"""Tiny stand-in for Frigate's nginx.

Frigate's Docker image puts nginx on port 5000. nginx strips the /api prefix
and forwards to the FastAPI app on 5001. This script does the same, so lab
commands that call http://localhost:5000/api/... work on a native install.

Run:  venv/bin/python bin/nginx_stub.py [--port 5000] [--upstream http://127.0.0.1:5001]
"""

import argparse
import logging

from aiohttp import ClientSession, web

log = logging.getLogger("nginx_stub")
HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


def make_handler(upstream: str):
    async def proxy(request: web.Request) -> web.StreamResponse:
        path = request.path
        if path.startswith("/api/"):
            path = path[len("/api") :]

        headers = {
            k: v for k, v in request.headers.items() if k.lower() not in HOP_HEADERS
        }
        port = request.transport.get_extra_info("sockname")[1]
        headers["x-server-port"] = str(port)

        async with ClientSession() as session:
            # nginx uses auth_request /auth and forwards its headers, so a
            # trusted internal-port request is accepted as admin here too.
            async with session.get(f"{upstream}/auth", headers=headers) as auth:
                for key in ("remote-user", "remote-role"):
                    if key in auth.headers:
                        headers[key] = auth.headers[key]

            async with session.request(
                request.method,
                f"{upstream}{path}",
                headers=headers,
                params=request.query,
                data=await request.read(),
                allow_redirects=False,
            ) as upstream_response:
                body = await upstream_response.read()
                return web.Response(
                    status=upstream_response.status,
                    body=body,
                    headers={
                        k: v
                        for k, v in upstream_response.headers.items()
                        if k.lower() not in HOP_HEADERS
                        and k.lower() != "content-length"
                    },
                )

    return proxy


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--upstream", default="http://127.0.0.1:5001")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", make_handler(args.upstream))
    log.info("nginx stand-in on :%s -> %s", args.port, args.upstream)
    web.run_app(app, host="127.0.0.1", port=args.port, print=None)


if __name__ == "__main__":
    main()
