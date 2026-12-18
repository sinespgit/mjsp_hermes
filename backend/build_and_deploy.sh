#/bin/bash
set -e
: "${HERMES_BACKEND_DIR:=$(pwd)}"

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

check_recordings_dir() {
  local dir="$1"
  if [ -z "$dir" ]; then
    echo "ERROR: ASTERISK_RECORDINGS_PATH is not set." >&2
    return 1
  fi
  # Probe with a hard timeout so a stale NFS/CIFS/SSHFS mount can't hang the script.
  # Using `ls -f` bypasses dentry cache and forces a real filesystem check.
  if ! timeout -k 2 3 sh -c 'test -d "$1" && ls -f "$1" >/dev/null 2>&1' _ "$dir"; then
    echo "ERROR: ASTERISK_RECORDINGS_PATH ($dir) is unavailable or hung." >&2
    return 1
  fi
}

if ! check_recordings_dir "$ASTERISK_RECORDINGS_PATH"; then
  if [ "${ALLOW_MISSING_RECORDINGS:-false}" = "true" ]; then
    echo "WARNING: Falling back to empty local dir /tmp/empty_asterisk_recordings" >&2
    mkdir -p /tmp/empty_asterisk_recordings
    export ASTERISK_RECORDINGS_PATH="/tmp/empty_asterisk_recordings"
  else
    echo "Aborting before 'docker compose up' to avoid deadlocking Docker." >&2
    echo "Fix/remount $ASTERISK_RECORDINGS_PATH, or run with ALLOW_MISSING_RECORDINGS=true." >&2
    exit 1
  fi
fi

sudo docker network create --subnet=172.20.0.0/16 hermes-network  2>/dev/null || true

cd ${HERMES_BACKEND_DIR} \
    && sudo rm -f datasets/naturezas_cache_vllm.json \
    && sudo docker compose build > build.log \
    && sudo docker compose up > stdout.log 2> stderr.log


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
    && sudo rm -f datasets/naturezas_cache_vllm.json \
    && sudo docker compose build > build.log \
    && sudo -E docker compose up > stdout.log 2> stderr.log
  )
}

deploy_hermes "$@"