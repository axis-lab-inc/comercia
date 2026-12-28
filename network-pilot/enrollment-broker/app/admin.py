"""Herramienta local del admin para el contrato v2. No expone nada por red.

  python -m app.admin import --phrase-file /ruta/protegida/frase.env \\
      --node-id node-droidark --role comercia-worker --service-token-ref node-droidark

Usa la misma configuración que el broker (AXIS_BROKER_DB, AXIS_BROKER_MASTER_KEY,
AXIS_BROKER_ADMIN_TOKEN, AXIS_SERVICE_TOKENS_FILE). Lee el archivo numerado
`1:valor` … `6:valor` sin imprimirlo y muestra solo enrollment_id, esquema,
contrato y caducidad.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "enrollment" / "client"))

import axis_enroll as client  # noqa: E402  normalización v2 compartida con el nodo

from .main import BrokerStore, CreateEnrollment, Settings  # noqa: E402


def main(argv: list[str] | None = None, settings: Settings | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    imp = sub.add_parser("import")
    imp.add_argument("--phrase-file", required=True)
    imp.add_argument("--node-id", required=True)
    imp.add_argument("--role", required=True)
    imp.add_argument("--service-token-ref", required=True)
    for name in ("status", "revoke"):
        sub.add_parser(name).add_argument("--enrollment-id", required=True)
    args = ap.parse_args(argv)
    try:
        store = BrokerStore(settings or Settings.from_env())
        if args.cmd == "status":
            out = store.status(args.enrollment_id)
            out = {k: out[k] for k in ("enrollment_id", "state", "attempts", "node_id", "role", "expires_at")}
        elif args.cmd == "revoke":
            store.revoke(args.enrollment_id)
            out = {"enrollment_id": args.enrollment_id, "state": "REVOKED"}
        else:
            request = CreateEnrollment(node_id=args.node_id, role=args.role, service_token_ref=args.service_token_ref)
            phrase = client.normalize_phrase_v2(client.read_numbered_file(args.phrase_file))
            out = store.create(request, imported_phrase=phrase)
            del phrase
    except client.EnrollError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return exc.code
    except HTTPException as exc:
        print(f"ERROR: {exc.detail}", file=sys.stderr)
        return 3
    except (RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
