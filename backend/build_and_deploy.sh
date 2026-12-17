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

sudo docker network create --subnet=172.20.0.0/16 hermes-network  2>/dev/null || true

cd ${HERMES_BACKEND_DIR} \
    && sudo rm -f datasets/naturezas_cache_vllm.json \
    && sudo docker compose build > build.log \
    && sudo docker compose up > stdout.log 2> stderr.log