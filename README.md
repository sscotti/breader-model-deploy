# B-reader model deploy (pull-only)

Certified [NIOSH B Readers](https://www.cdc.gov/niosh/chestradiography/php/about/) remain
relatively few compared with the occupational population still eligible for pneumoconiosis
screening. The ILO publishes an [abbreviated classification reading sheet](https://www.ilo.org/publications/guidelines-use-ilo-international-classification-radiographs-pneumoconioses-1)
(2022 guidelines) that records technical quality, small-opacity shape/size, a 4-point
profusion, large opacities (0 / A / B / C), and a yes/no pleural screen with laterality
for thickening and calcification. This stack does **not** implement that form in full.
It approximates the items used most often in practice: a **simplified profusion (0–3)**,
a coarse small-opacity type (**round** vs **irregular / interstitial**), **large-opacity**
stage, and **selected pleural** findings, plus the usual parenchymal screens (normal vs not, Q2A / Q3A).

**For research and investigational use only. Not for clinical use.** Outputs are research,
education, and decision-support aids. They are not a certified B-read and must not be used
for patient care.

This folder runs the **B-reader CXR stack** from pre-built Docker Hub images. A clone of the
full training repo is not required.

**GitHub:** [github.com/sscotti/breader-model-deploy](https://github.com/sscotti/breader-model-deploy) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Code of Conduct](CODE_OF_CONDUCT.md)

| Service | Image | Visibility |
| --- | --- | --- |
| CXAS preprocess API | `sdscotti/cxr-preprocess-api` | Public |
| Ark inference | `sdscotti/breader-inference` | **Private** (Hub login required) |
| Caddy (TLS) | `caddy` | Public HTTPS gateway |

## Which image should I use?

| Use case | Image | How to start |
| --- | --- | --- |
| Hosted Linux AMD64 | `sdscotti/breader-inference:latest` | Follow the [quick start](#quick-start) to pull the private thin release. |
| Local Apple Silicon test | `sdscotti/breader-inference:thin-local` | [Use the locally built image](#thin-ark-deployment). The older inference tag `:arm64` can contain research data. |
| Private ARK neighbors | Either thin image | [Mount embeddings and metadata](#private-ark-neighbors). Images are optional for thumbnails. |
| Full research with Google ELIXR and reference images | `localhost/breader-inference-dev:local` | In the separate research repo root, run `docker compose build inference`. Keep it local. |

Use this folder’s `.env` for `THIN_INFER_IMAGE`. The parent research repo has
its own `.env` and Compose file. Running Compose there selects the full image.

## What you get

- **DICOM or PNG** upload → CXAS anatomy-aware preprocessing → **Ark** embedding
- **Ten classifier heads** (Q2A, Q3A, normal vs not, pleural screen/face/diaphragm, profusion 0–3,
  full ILO category, small-opacity type, large-opacity stage)
- **Public default access:** `INFER_ACCESS_MODE=api`. REST requires an inference API key.
  Gradio is available only when an operator sets `open` or `ui`.
- **Neighbor retrieval is off** unless the private research override mounts a reference index.
  Public `/predict` responses return predictions and the research warning.

<img src="images/gui.png" alt="Simplified ILO B-reader inference GUI with research-use warning" width="640" />

When the Gradio UI is enabled, it shows the research-use warning and a simple cookie notice.
Do not upload identifiable patient images.

The GitHub repo is public. Pulling the inference image still needs a `DOCKER_HUB_TOKEN`
from the developer.

Ark weights and bundled heads ship **inside** the inference image.
CXAS UNet weights download on first start (or seed via `cxas/weights/`).

## What ships in this folder

```text
breader-model-deploy/
  docker-compose.yml      # pull + run (no build:)
  .env.sample             # copy → .env
  pull.sh                 # docker login + compose pull
  scripts/                # gen_localhost_certs.sh, issue_api_key.py
  caddy/                  # Caddyfile + entrypoint (HTTPS gateway)
  certs/                  # self-signed TLS (generate locally; gitignored)
  auth/                   # hashed API-key store (generate locally; gitignored)
  API.md                  # predict / heads summary for operators
  LICENSE                 # Apache-2.0 (original glue / docs in this folder)
  NOTICE                  # third-party model / data attributions
  TERMS.md                # intended use for the assembled Docker stack
  images/gui.png          # Gradio UI screenshot
  cxas/weights/           # optional UNet seed (see README there)
```

## Requirements

- Docker Engine 24+ and Docker Compose v2
- **Docker Desktop → Settings → Resources → Memory: 12 GB+** (inference + CXAS on CPU)
- ~15 GB free disk (images + CXAS weights)
- **Read access** to private image `sdscotti/breader-inference` (Hub read token `DOCKER_HUB_TOKEN` from the maintainer)
- The thin Hub release targets linux/amd64. Use a native thin build on Apple Silicon.

## Thin ARK deployment

The default inference tag is `sdscotti/breader-inference:latest`. It excludes Google
weights, training radiographs, reference embeddings, neighbor metadata and labels.
Legacy `INFER_IMAGE` values are ignored. Pull before starting to replace cached
copies of the older `:latest` image. Earlier versions and the separate `:amd64`
and `:arm64` tags may contain the full research cohort. Pin a verified digest
for reproducible deployment.

For Apple Silicon, build with `python3 inference/scripts/build_thin.py` in the
parent research repo. Then run the following from `breader-model-deploy/`
after preparing certificates and keys. These overrides apply to this command only.
The `:arm64` tag below selects the separate CXAS preprocessing service.

```bash
THIN_INFER_IMAGE=sdscotti/breader-inference:thin-local \
CXAS_API_IMAGE=sdscotti/cxr-preprocess-api:arm64 \
docker compose -f docker-compose.yml -f compose.thin.yaml up -d
```

The optional `compose.thin.yaml` override enforces API-only access and standard
model paths. For a published release use the quick start below.

### Private ARK neighbors

Use a separate private host or project with free ports. Keep reference files
outside this checkout. Point `ARK_REFERENCE_DIR` to a matching pair of
`neighbors_embeddings.npy` (ARK-1376) and `neighbors_metadata.csv` from the
same prepared profile, in identical row order. The metadata can include labels
and identifiers. Both files mount read-only. Caddy is inactive by default in
this variant and the inference port binds to localhost.

```bash
export ARK_REFERENCE_DIR=/absolute/path/to/ark_1376_8bit
export COMPOSE_FILE=docker-compose.yml:compose.thin.yaml:compose.thin.research.yaml
# For the AMD64 Hub release, log in and pull first.
docker compose -p breader-private pull
docker compose -p breader-private up -d
```

For a native Mac build, keep the same exports above and replace both Docker
commands with the following. Choose unused host ports if another stack is running.

```bash
THIN_INFER_IMAGE=sdscotti/breader-inference:thin-local \
CXAS_API_IMAGE=sdscotti/cxr-preprocess-api:arm64 \
docker compose -p breader-private up -d
```

Use a separate shell for private research so `COMPOSE_FILE` cannot accidentally
enable reference mounts in the hosted stack.

An authenticated `POST /predict` with `top_k=3` returns the three nearest
matches in the full response, including IDs, cosine similarities and available
labels. Keep this endpoint private because responses may include file paths.
The default hosted configuration returns no neighbors.

For optional thumbnails, also set `ARK_REFERENCE_IMAGES` to a directory of PNGs
matching the metadata basenames and append `:compose.thin.images.yaml` to the
private `COMPOSE_FILE` before starting. The read-only mount targets `/data/images`.
Leave this override out for image-free search.

## Quick start

```bash
cd breader-model-deploy
[ -f .env ] || cp .env.sample .env
# Edit .env: set DOCKER_HUB_TOKEN (read-only PAT)

# TLS cert, then inference API keys
EXTRA_DNS=breader.medinformatics.eu ./scripts/gen_localhost_certs.sh
python3 scripts/issue_api_key.py --id researcher-1 --key-out auth/researcher-1.key

./pull.sh
docker compose up -d
```

Open:

- **Inference HTTPS:** `https://breader.medinformatics.eu/` when that hostname is deployed, or `https://<host>:8443/` for a local Caddy test. Public default is API-key mode. Set `INFER_ACCESS_MODE=ui` to keep Gradio open and require a key only for REST.
- **Inference HTTP (localhost debug only):** [http://127.0.0.1:7860/](http://127.0.0.1:7860/)
- **CXAS:** localhost-only (`8081`). For CXAS from another machine use SSH, e.g. `ssh -L 8081:127.0.0.1:8081 user@host`

Archive, OHIF labeling, and the ILO PDF plugin live in the private research repo, not in this pack.

First CXAS start may take several minutes while UNet weights download (unless seeded).

### TLS, hostname, and access mode

Public HTTPS is terminated by Caddy. Production hostname is `breader.medinformatics.eu` (`CADDY_HOSTNAME`). Other `Host` headers (including raw IP) get HTTP 421.

**Cloudflare A record**

1. Point `breader.medinformatics.eu` at the deploy host.
2. Start **DNS-only** (grey cloud) if the origin uses a self-signed cert on `:8443` or `:443`.
3. If you orange-cloud (proxy): set SSL/TLS to **Full** (not Flexible). **Full (strict)** needs a [Cloudflare Origin CA](https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/) cert saved as `certs/localhost.crt` + `certs/localhost.key`.
4. Open the host port (`CADDY_HTTPS_PORT`, default 8443; use `443` for standard HTTPS: `CADDY_HTTPS_PORT=443` maps `443:8443`).

Regenerate the origin cert with the DNS name:

```bash
EXTRA_DNS=breader.medinformatics.eu ./scripts/gen_localhost_certs.sh
docker compose up -d --force-recreate caddy
```

**Access mode** (`INFER_ACCESS_MODE`):

- `open` — Gradio and the API are wide open. Local research default.
- `ui` — Gradio stays open. `POST /predict`, `/docs`, and `/metadata` require `Authorization: Bearer`.
- `api` — public default. Gradio is off. REST requires a Bearer key.

Issue or revoke keys with `python3 scripts/issue_api_key.py`. Store only the hashed file `auth/api_keys.json`. Recreate inference after changing the mode or key store:

```bash
docker compose up -d --force-recreate inference
```

Do **not** commit `.env`, `auth/api_keys.json`, or plaintext `*.key` files.

## Verify

```bash
docker compose ps
curl -sS http://127.0.0.1:8081/health
# Through Caddy (-k for self-signed). /healthz stays public.
curl -sk https://127.0.0.1:8443/healthz \
  | jq '{status, embedding_backend, access_mode}'
# Unauthenticated REST should be 401 in ui/api modes
curl -sk -o /dev/null -w '%{http_code}\n' -X POST https://127.0.0.1:8443/predict
```

Use Gradio when the mode is `open` or `ui`, or see [API.md](API.md) for `curl` examples.

## Pin a release

The `:latest` tag can change. To keep the verified thin AMD64 build, set
the following in this folder’s `.env`. Remove the pin to follow future releases.

```bash
THIN_INFER_IMAGE=sdscotti/breader-inference@sha256:ad000bd52ab1329a6784d580834bfb91475ffd3661cfb290666023d8310dd350
```

Then `./pull.sh && docker compose up -d --force-recreate`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `pull access denied` on inference | `docker login` with read token; confirm access to private repo |
| Caddy exits: missing cert | Run `./scripts/gen_localhost_certs.sh`; recreate caddy |
| Browser TLS warning | Expected for self-signed; or use Cloudflare Origin CA for Full (strict) |
| `401` on public HTTPS | Missing or invalid Bearer key; issue a key or set `INFER_ACCESS_MODE=open` for a private open instance |
| `421` on public HTTPS | `Host` is not `CADDY_HOSTNAME` (use `https://breader.medinformatics.eu/`, not the raw IP) |
| Gradio **“Connection to the server was lost”** on Run Inference | Usually **OOM** (exit 137). Raise Docker Desktop memory to **12 GB+**; `docker compose up -d --force-recreate inference` |
| Inference restarts in a loop | `docker compose logs inference --tail 50`; check OOM in `docker events` |
| Inference starts before CXAS ready | Wait for `cxas-api` healthy; restart inference |
| CXAS slow first boot | Normal; or add `UNet_ResNet50_default.pth` under `cxas/weights/` |
| Old model after maintainer push | `./pull.sh && docker compose up -d --force-recreate` |
| Port in use | Change `*_HOST_PORT` / `CADDY_HTTPS_PORT` in `.env` |

## Upstream resources

This stack builds on the following public models and tools (weights and packaging are separate; see each project’s license / access terms):

| Resource | Role in this deploy |
| --- | --- |
| [Ark / Ark+](https://github.com/jlianglab/Ark) (jlianglab) | Swin-Large CXR foundation encoder used for **1376-D embeddings** and the classifier heads |
| [Google CXR Foundation (ELIXR)](https://huggingface.co/google/cxr-foundation/tree/main) | Development comparison only, excluded from thin releases ([Health AI Developer Foundations](https://developers.google.com/health-ai-developer-foundations) terms apply on Hugging Face) |
| [Chest X-Ray Anatomy Segmentation (CXAS)](https://github.com/ConstantinSeibold/ChestXRayAnatomySegmentation) | Anatomy segmentation used by the **preprocess API** (crop / lung-aware normalization before embed) |

Ark checkpoint used here: `Ark6_swinLarge768_ep50` (request / download via the Ark project’s published channels). CXAS UNet weights are fetched on first container start or seeded under `cxas/weights/`.

### Training data

Labeled chest radiographs used to train the classifier heads were obtained through the
[NIOSH B Reader Program](https://www.cdc.gov/niosh/chestradiography/php/about/), including images
associated with the NIOSH [Chest Image Repository](https://archive.cdc.gov/www_cdc_gov/niosh/topics/chestradiography/repository.html)
(CIR). NIOSH does not endorse this software; any classification outputs are
research / decision-support only and are not a substitute for a certified B Reader.

## Model performance (OOF)

Expanded cohort out-of-fold comparison: **Google ELIXR vs Ark** (primary production
encoder is Ark). Regenerated **2026-08-02** (pleural thresholds now **max F1**).

| | |
| --- | --- |
| **Primary encoder** | Ark 1376-D heads bundled in the inference image |
| **Comparison encoder** | Google ELIXR heads, research comparison only |
| **Training cohort** | About 1,205 labeled films, including VinDr-augmented training labels |
| **Labels** | Consensus B-reader labels |

### Summary (primary metric per task)

| Task | Primary metrics | Google | Ark | Δ (Ark − Google) | Edge |
| --- | --- | --- | --- | --- | --- |
| q2a_binary | AUROC / F1 | 0.962 / 0.910 | 0.973 / 0.926 | +0.011 / +0.017 | Ark |
| q3a_binary | AUROC / F1 | 0.860 / 0.609 | 0.873 / 0.623 | +0.013 / +0.014 | Ark |
| normal_vs_not | AUROC / F1 | 0.965 / 0.815 | 0.974 / 0.841 | +0.009 / +0.026 | Ark |
| profusion_0-3 | QWK / MAE | 0.855 / 0.282 | 0.887 / 0.229 | +0.032 / −0.053 | Ark |
| profusion_full_category | QWK / Accuracy | 0.897 / 0.452 | 0.921 / 0.481 | +0.024 / +0.028 | Ark |
| small_opacities_multiclass_pure | Macro F1 / Macro AUROC | 0.803 / 0.938 | 0.831 / 0.953 | +0.028 / +0.015 | Ark |
| large_opacity_present | AUROC / F1 | 0.976 / 0.745 | 0.987 / 0.830 | +0.011 / +0.085 | Ark |
| large_opacities | QWK / MAE | 0.744 / 0.111 | 0.813 / 0.086 | +0.069 / −0.025 | Ark |
| pleural_calc_any | AUROC / F1 | 0.874 / 0.487 | 0.899 / 0.590 | +0.025 / +0.102 | Ark |
| pleural_calc_face | AUROC / MAP | 0.884 / 0.470 | 0.933 / 0.682 | +0.049 / +0.211 | Ark |
| pleural_calc_diaphragm | AUROC / F1 | 0.883 / 0.447 | 0.889 / 0.524 | +0.006 / +0.077 | Ark |

Binary / pleural operating points use **max F1** on pooled OOF. OOF metrics are the
generalization estimate for these heads. In-sample / full-cohort rescored numbers look stronger
and are **not** for publication. Not a clinical validation; an independent labeled set is still
needed before claiming deploy-ready performance.

### Sample sizes

| Task | n | Head |
| --- | --- | --- |
| q2a_binary | 1196 | lr |
| q3a_binary | 1196 | lr |
| normal_vs_not | 1196 | lr |
| profusion_0-3 | 1196 | ordinal_logit |
| profusion_full_category | 1196 | ordinal_logit |
| small_opacities_multiclass_pure | 754 | multinomial_logistic_regression |
| large_opacity_present | 1196 | lr |
| large_opacities | 1196 | ordinal_logit |
| pleural_calc_any | 1196 | pleural_calc_multilabel |
| pleural_calc_face | 1196 | pleural_calc_multilabel |
| pleural_calc_diaphragm | 1196 | pleural_calc_multilabel |

## License

- **Original code** in this folder (compose, scripts, docs):
  [Apache License 2.0](LICENSE) — Copyright 2026 Stephen Douglas Scotti.
- **Assembled stack / Docker images** (Ark weights and CXAS):
  see [NOTICE](NOTICE) and [TERMS.md](TERMS.md). Intended for **research and
  education** only; see the upstream terms for the included components. Not a medical
  device and not a substitute for a certified B Reader.

## Maintainers (build + push from the private research repo)

From the parent research repo, run `inference/scripts/release_thin.sh` for a
local linux/amd64 build and regression check. An authorized publisher can run
`inference/scripts/release_thin.sh --push` to rebuild, verify and publish the
thin AMD64 image as `:latest`. The development Dockerfile contains Google weights and
reference data. Never publish or retag that image for distribution.
