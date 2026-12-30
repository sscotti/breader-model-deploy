#!/usr/bin/env python3
"""Issue a deploy-pack inference API key. Stores only the SHA-256 verifier."""

from __future__ import annotations

import argparse
import hashlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key() -> str:
    return "inf_" + secrets.token_urlsafe(32)


def _load(path: Path) -> dict:
    if not path.is_file():
        return {"keys": []}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("keys"), list):
        raise SystemExit(f"Invalid key store: {path}")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--role", default="researcher")
    parser.add_argument("--store", type=Path, default=ROOT / "auth" / "api_keys.json")
    parser.add_argument("--expires-at", default="")
    parser.add_argument("--rate-limit", type=int, default=30)
    parser.add_argument("--key-out", type=Path, default=None)
    parser.add_argument("--revoke", action="store_true")
    args = parser.parse_args()

    store_path = args.store.expanduser().resolve()
    store_path.parent.mkdir(parents=True, exist_ok=True)
    payload = _load(store_path)
    keys = payload["keys"]

    if args.revoke:
        found = False
        for row in keys:
            if str(row.get("id")) == args.id:
                row["revoked"] = True
                found = True
        if not found:
            raise SystemExit(f"No key id {args.id!r} in {store_path}")
        store_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Revoked {args.id} in {store_path}")
        return

    raw = generate_api_key()
    record = {
        "id": args.id,
        "sha256": hash_api_key(raw),
        "role": args.role,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": args.expires_at or None,
        "revoked": False,
        "rate_limit_per_minute": max(1, int(args.rate_limit)),
    }
    keys[:] = [row for row in keys if str(row.get("id")) != args.id]
    keys.append(record)
    store_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if args.key_out is not None:
        out = args.key_out.expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(raw + "\n", encoding="utf-8")
        out.chmod(0o600)
        print(f"Wrote key {args.id} verifier to {store_path}")
        print(f"Wrote plaintext key to {out}")
        return
    print(raw)


if __name__ == "__main__":
    main()
