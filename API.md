# Inference API (deploy summary)

This page covers what operators need for the pull-only stack.

**For research and investigational use only. Not for clinical use.**

## Access

`INFER_ACCESS_MODE` selects one of three modes:

| Mode | Gradio | REST API |
| --- | --- | --- |
| `open` | open | open |
| `ui` | open | Bearer key required |
| `api` (public default) | off | Bearer key required |

Send `Authorization: Bearer <key>` when a key is required. `GET /healthz` stays public.
In `api` mode, `GET /` is a public research notice. Docker Hub tokens are not accepted.

Issue keys with `python3 scripts/issue_api_key.py`. The store keeps SHA-256 verifiers only.

## Endpoints

Public entry: **HTTPS** via Caddy. When that hostname is deployed, use **`https://breader.medinformatics.eu/`**. Local Caddy tests can use `https://127.0.0.1:8443/`.

| URL | Purpose |
| --- | --- |
| `https://127.0.0.1:8443/healthz` | Liveness + `embedding_backend`, `retrieval_kinds`, CXAS status |
| `https://127.0.0.1:8443/metadata` | Artifact profile and retrieval options. Requires a key in `ui` and `api` modes. |
| `https://127.0.0.1:8443/predict` | DICOM or PNG → heads. Neighbor retrieval is off on the public stack. |
| `https://127.0.0.1:8443/docs` | OpenAPI / Swagger. Requires a key in `ui` and `api` modes. |
| `https://127.0.0.1:8443/` | Gradio in `open` and `ui` modes. Public research notice in `api` mode. |

Host port `7860` is bound to **localhost only** for debugging.

## `POST /predict`

**Content-Type:** `multipart/form-data`

| Field | Required | Default | Notes |
| --- | --- | --- | --- |
| `file` | yes | — | PNG or DICOM |
| `top_k` | no | 3 | Ignored while `INFER_ENABLE_RETRIEVAL=false` |
| `retrieval_embedding` | no | `ark-1376` | Ignored while retrieval is disabled |
| `include_neighbor_thumbnails` | no | false | Ignored while retrieval is disabled |
| `response_format` | no | public default | Public default returns predictions and the research warning |

**Classifier heads** (always Ark 1376-D embeddings):

| Key | Summary label |
| --- | --- |
| `q2a` | Q2A — any small opacity |
| `q3a` | Q3A — any pleural abnormality |
| `normal_vs_not` | Strict normal vs not-normal |
| `pleural_calc_any` | Pleural calc — screen (any site) |
| `pleural_calc_face` | Pleural calc (face) |
| `profusion_0_3` | Small opacity profusion (0–3) |
| `profusion_full_category` | Full ILO small-opacity category |
| `small_opacities_multiclass` | Small opacity type (pure cohort) |
| `large_opacity_stage` | Large opacity stage |

Public responses include: `For research and investigational use only. Not for clinical use.`
Neighbor retrieval stays off unless `INFER_ENABLE_RETRIEVAL=true` on a private instance.

## Example (through Caddy)

Use `-k` for a self-signed origin cert. When REST access requires a key:

```bash
curl -sk \
  -H "Authorization: Bearer $INFER_API_KEY" \
  -X POST https://breader.medinformatics.eu/predict \
  -F "file=@study.dcm" | jq .
```

Localhost debug follows the running process: open in `open` mode, Bearer required for REST
in `ui` and `api` modes.
