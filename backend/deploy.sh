#!/usr/bin/env bash

deploy_hermes() {
  local backend_dir="${HERMES_BACKEND_DIR:-$(pwd)}"

  # Carrega variáveis do .env se existir
  if [ -f "${HERMES_BACKEND_DIR}/.env" ]; then
    # Sanitiza CRLF e exporta apenas linhas do tipo NOME=VALOR (ignora comentários/linhas vazias)
    while IFS= read -r line; do
      case "$line" in
        ''|\#*) continue;;
      esac
      if [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]]; then
        name=${BASH_REMATCH[1]}
        value=${BASH_REMATCH[2]}
        if [[ "$value" =~ ^\".*\"$|^'.*'$ ]]; then
          eval "export $name=$value"
        else
          value_escaped=$(printf '%s' "$value" | sed "s/'/'\"'\"'/g")
          eval "export $name='$value_escaped'"
        fi
      fi
    done < <(sed 's/\r$//' "${HERMES_BACKEND_DIR}/.env")
  fi

  if [ -z "$ASTERISK_RECORDINGS_PATH" ] || \
     ! timeout -k 2 3 sh -c 'test -d "$1" && ls -f "$1" >/dev/null 2>&1' _ "$ASTERISK_RECORDINGS_PATH"; then
    if [ "${ALLOW_MISSING_RECORDINGS:-false}" = "true" ]; then
      echo "WARNING: $ASTERISK_RECORDINGS_PATH unavailable; using /tmp/empty_asterisk_recordings" >&2
      mkdir -p /tmp/empty_asterisk_recordings
      export ASTERISK_RECORDINGS_PATH="/tmp/empty_asterisk_recordings"
    else
      echo "ERROR: ASTERISK_RECORDINGS_PATH ($ASTERISK_RECORDINGS_PATH) is unavailable or hung. Skipping docker compose up." >&2
      return 1
    fi
  fi

  sudo docker network create --subnet=172.20.0.0/16 hermes-network 2>/dev/null || true

  (
    cd "$backend_dir" \
      && rm -f datasets/naturezas_cache_vllm.json \
      && sudo -E docker compose up > stdout.log 2> stderr.log
  )
}

deploy_hermes "$@"