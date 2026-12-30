# Inference API keys

This folder holds the hashed key store used when `INFER_ACCESS_MODE` is `ui` or `api`.

Generate keys locally. Do not commit `api_keys.json` or plaintext `*.key` files.

```bash
python3 scripts/issue_api_key.py --id researcher-1 --key-out auth/researcher-1.key
```

The store keeps SHA-256 verifiers only. Send keys as `Authorization: Bearer <key>`.
