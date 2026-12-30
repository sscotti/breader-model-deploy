#!/bin/sh
# Fail fast if TLS certs are missing. Access control is inference API keys.
set -eu

CERT=/etc/caddy/certs/localhost.crt
KEY=/etc/caddy/certs/localhost.key

HOST="${CADDY_HOSTNAME:-}"
if [ -n "$HOST" ]; then
  cat >/tmp/caddy-hostgate.inc <<EOF
	@foreign not host ${HOST}
	handle @foreign {
		respond "Use https://${HOST}/" 421
	}
EOF
else
  echo "	# no host lock (CADDY_HOSTNAME empty)" >/tmp/caddy-hostgate.inc
fi

cat >/tmp/caddy-site.inc <<EOF
	handle {
		reverse_proxy inference:7860 {
			flush_interval -1
		}
	}
EOF

if [ ! -f "$CERT" ] || [ ! -f "$KEY" ]; then
  echo "ERROR: missing TLS cert/key at $CERT / $KEY" >&2
  echo "On the host, from breader-model-deploy/:  EXTRA_DNS=breader.medinformatics.eu ./scripts/gen_localhost_certs.sh" >&2
  exit 1
fi

echo "Caddy host=${HOST:-*} listen=:8443" >&2
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
