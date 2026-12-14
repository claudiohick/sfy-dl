#!/usr/bin/env bash
set -e

# Diretório base do script
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Porta e Host padrão (podem ser sobrescritos via env)
HOST="${SPOTIFY_SERVER_HOST:-127.0.0.1}"
PORT="${SPOTIFY_SERVER_PORT:-8000}"

# Garante que o ambiente virtual existe
if [ ! -d ".venv" ]; then
    echo "⚠️  Ambiente virtual (.venv) não encontrado. Criando com uv..."
    uv venv
    uv pip install -e ".[server]"
fi

# Verifica se credentials.json existe
if [ ! -f "credentials.json" ]; then
    echo "⚠️  ATENÇÃO: credentials.json não encontrado!"
    echo "   Execute primeiro o login inicial uma única vez:"
    echo "   .venv/bin/python spike_download.py"
    echo ""
fi

# Verifica se .env existe
if [ ! -f ".env" ]; then
    echo "⚠️  ATENÇÃO: Arquivo .env não encontrado!"
    echo "   Copie o .env.example e configure suas credenciais SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET."
    echo ""
fi

echo "🚀 Iniciando Spotify Media Sidecar em http://${HOST}:${PORT}..."
exec .venv/bin/uvicorn spotify_media.server:app --host "$HOST" --port "$PORT"
