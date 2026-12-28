"""Arranque del broker solo con HTTPS: sin certificado y llave no arranca.

  python -m app.serve --cert cert.pem --key key.pem --host <IP-privada> --port 8443

Los secretos llegan por entorno o secret store (ver README).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cert", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8443)
    args = ap.parse_args(argv)
    for f in (args.cert, args.key):
        if not Path(f).is_file():
            print(f"ERROR: falta {f}", file=sys.stderr)
            return 2
    import uvicorn

    uvicorn.run("app.main:create_app", factory=True, host=args.host, port=args.port,
                ssl_certfile=args.cert, ssl_keyfile=args.key, access_log=False, server_header=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
