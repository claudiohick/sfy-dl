"""
spike.py — prova fim a fim do fluxo Spotify direto

Fluxo:
  query → Spotify Web API search → track_id
       → librespot session (user/pass ou credentials.json)
       → content_feeder.load() → OGG stream direto do Spotify
       → arquivo local .ogg

Uso:
  .venv/bin/python spike.py "massive attack teardrop"

Credenciais lidas de variáveis de ambiente ou arquivo .env:
  SPOTIFY_CLIENT_ID       — Spotify Developer App
  SPOTIFY_CLIENT_SECRET   — Spotify Developer App
  SPOTIFY_USERNAME        — email ou username da conta Spotify
  SPOTIFY_PASSWORD        — senha da conta Spotify
"""

import os
import sys
import base64
import logging
from pathlib import Path

import httpx
from librespot.core import Session
from librespot.audio.decoders import VorbisOnlyAudioQuality, AudioQuality
from librespot.metadata import TrackId

# ── logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("spike")
logging.getLogger("librespot").setLevel(logging.WARNING)


# ── config ────────────────────────────────────────────────────────────────────
def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))

_load_dotenv()

CLIENT_ID        = os.environ.get("SPOTIFY_CLIENT_ID", "")
CLIENT_SECRET    = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
USERNAME         = os.environ.get("SPOTIFY_USERNAME", "")
PASSWORD         = os.environ.get("SPOTIFY_PASSWORD", "")
CREDENTIALS_FILE = Path(os.environ.get("SPOTIFY_CREDENTIALS_FILE", "credentials.json"))
OUTPUT_DIR       = Path(os.environ.get("SPIKE_OUTPUT_DIR", "."))


# ── etapa 1: busca via Web API ─────────────────────────────────────────────────
def get_web_api_token() -> str:
    if not CLIENT_ID or not CLIENT_SECRET:
        raise RuntimeError(
            "SPOTIFY_CLIENT_ID e SPOTIFY_CLIENT_SECRET são necessários.\n"
            "Copie .env.example para .env e preencha."
        )
    creds = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    r = httpx.post(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {creds}"},
        data={"grant_type": "client_credentials"},
        timeout=15,
    )
    r.raise_for_status()
    log.info("Web API token obtido (Client Credentials)")
    return r.json()["access_token"]


def search_track(query: str, token: str, limit: int = 5) -> list:
    r = httpx.get(
        "https://api.spotify.com/v1/search",
        headers={"Authorization": f"Bearer {token}"},
        params={"q": query, "type": "track", "limit": limit},
        timeout=15,
    )
    r.raise_for_status()
    items = r.json()["tracks"]["items"]
    results = []
    for item in items:
        results.append({
            "id":          item["id"],
            "uri":         item["uri"],
            "title":       item["name"],
            "artists":     [a["name"] for a in item["artists"]],
            "album":       item["album"]["name"],
            "duration_ms": item["duration_ms"],
        })
    log.info("Busca retornou %d resultado(s)", len(results))
    return results


# ── etapa 2: sessão librespot ──────────────────────────────────────────────────
def build_session() -> Session:
    builder = Session.Builder()

    if CREDENTIALS_FILE.exists():
        log.info("Usando credentials salvas: %s", CREDENTIALS_FILE)
        return builder.stored_file(str(CREDENTIALS_FILE)).create()

    if USERNAME and PASSWORD:
        log.info("Autenticando com username/password…")
        return builder.user_pass(USERNAME, PASSWORD).create()

    raise RuntimeError(
        "\n\n⛔ Nenhuma credencial de playback encontrada.\n"
        "  Opção A: defina SPOTIFY_USERNAME e SPOTIFY_PASSWORD no .env\n"
        "  Opção B: coloque credentials.json em: " + str(CREDENTIALS_FILE) + "\n"
        "  Veja .env.example para instruções.\n"
    )


# ── etapa 3: download do stream ────────────────────────────────────────────────
def download_track(session: Session, track_id: str, output_dir: Path) -> Path:
    spotify_id = TrackId.from_base62(track_id)
    quality    = VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH)

    log.info("Solicitando stream para track %s …", track_id)
    stream = session.content_feeder().load(spotify_id, quality, False, None)

    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"{track_id}.ogg"

    log.info("Baixando → %s", out_path)
    raw = stream.input_stream.stream()
    with open(out_path, "wb") as f:
        total = 0
        while True:
            chunk = raw.read(65536)
            if not chunk:
                break
            f.write(chunk)
            total += len(chunk)

    size_mb = out_path.stat().st_size / 1_048_576
    log.info("Salvo: %s (%.2f MB)", out_path, size_mb)
    return out_path


# ── main ───────────────────────────────────────────────────────────────────────
def main() -> None:
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "massive attack teardrop"
    log.info("Query: %r", query)

    # 1. Busca
    token   = get_web_api_token()
    results = search_track(query, token)

    if not results:
        log.error("Sem resultados para: %r", query)
        sys.exit(1)

    print("\n=== Resultados ===")
    for i, t in enumerate(results):
        artists = ", ".join(t["artists"])
        dur     = t["duration_ms"] // 1000
        print(f"  {i+1}. {artists} — {t['title']}  [{dur//60}:{dur%60:02d}]")
        print(f"     Album: {t['album']}")
        print(f"     URI:   {t['uri']}")
    print()

    # Seleciona o primeiro resultado
    track = results[0]
    log.info("Selecionado: %s — %s  (id=%s)", track["artists"][0], track["title"], track["id"])

    # 2. Sessão librespot
    session = build_session()
    log.info("Sessão autenticada como: %s", session.username())

    # 3. Download direto do Spotify
    out = download_track(session, track["id"], OUTPUT_DIR)

    print(f"\n✅  Arquivo obtido diretamente do Spotify: {out}")
    print(f"    Formato : OGG Vorbis (stream nativo Spotify, sem reencoding)")
    print(f"    Tamanho : {out.stat().st_size / 1_048_576:.2f} MB")


if __name__ == "__main__":
    main()
