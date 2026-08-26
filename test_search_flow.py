import os
import sys
import base64
import httpx
import time
from pathlib import Path
from librespot.core import Session, ApResolver
from librespot.audio.decoders import VorbisOnlyAudioQuality, AudioQuality
from librespot.metadata import TrackId

def load_dotenv(path: Path = Path(".env")):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

load_dotenv()

CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "")

def search(query: str):
    if not CLIENT_ID or not CLIENT_SECRET:
        print("Erro: SPOTIFY_CLIENT_ID e SPOTIFY_CLIENT_SECRET precisam estar no .env")
        sys.exit(1)
    
    creds = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    r = httpx.post(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {creds}"},
        data={"grant_type": "client_credentials"},
    )
    if r.status_code != 200:
        print(f"Erro ao obter token de busca: {r.status_code} - {r.text}")
        sys.exit(1)
    
    token = r.json()["access_token"]
    res = httpx.get(
        "https://api.spotify.com/v1/search",
        headers={"Authorization": f"Bearer {token}"},
        params={"q": query, "type": "track", "limit": 5},
    )
    items = res.json().get("tracks", {}).get("items", [])
    return items

def get_session(max_retries=5):
    for attempt in range(1, max_retries + 1):
        try:
            return Session.Builder().stored_file("credentials.json").create()
        except (ConnectionRefusedError, OSError) as e:
            if attempt == max_retries:
                raise
            time.sleep(0.5)

def download(track_id: str, title: str):
    print(f"\n[Download] Conectando sessão librespot salva (headless)...")
    session = get_session()
    print(f"[Download] Conectado como: {session.username()}")
    
    spotify_id = TrackId.from_base62(track_id)
    quality = VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH)
    
    print(f"[Download] Obtendo stream para '{title}' (ID: {track_id})...")
    content = session.content_feeder().load(spotify_id, quality, False, None)
    
    out_file = Path(f"{track_id}.ogg")
    raw_stream = content.input_stream.stream()
    with open(out_file, "wb") as f:
        while True:
            chunk = raw_stream.read(65536)
            if not chunk:
                break
            f.write(chunk)
            
    print(f"[Sucesso] Arquivo salvo: {out_file.resolve()} ({out_file.stat().st_size / (1024*1024):.2f} MB)")

if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "Pink Floyd Comfortably Numb"
    print(f"Buscando por: '{q}'...")
    results = search(q)
    for i, t in enumerate(results):
        print(f"{i+1}. {t['artists'][0]['name']} - {t['name']} (ID: {t['id']})")
    
    if results:
        choice = results[0]
        download(choice["id"], choice["name"])
