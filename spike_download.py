"""
Spike Mínimo: Download Direto de Track Conhecida via librespot OAuth

Fluxo:
  Track ID/URI conhecida -> librespot (OAuth / credentials.json) -> stream OGG -> arquivo local

NÃO precisa de SPOTIFY_CLIENT_ID nem SPOTIFY_CLIENT_SECRET.
O librespot cuida do OAuth oficial do cliente Spotify internamente e salva credentials.json.
"""

import sys
import logging
from pathlib import Path
from librespot.core import Session
from librespot.audio.decoders import VorbisOnlyAudioQuality, AudioQuality
from librespot.metadata import TrackId

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("spike_download")
logging.getLogger("librespot").setLevel(logging.INFO)

# Track de teste padrão (Linkin Park - Numb ou Massive Attack - Teardrop)
# Numb: 2nLtzopw4rPStephenQKn2P (ou URI spotify:track:2nLtzopw4rPStephenQKn2P)
# Teardrop: 67Hna13dNDkZvBpTXRIaOJ
DEFAULT_TRACK = "67Hna13dNDkZvBpTXRIaOJ"

def auth_callback(url: str):
    print("\n" + "=" * 80)
    print("AUTENTICAÇÃO NECESSÁRIA (OAuth):")
    print(f"Abra o link abaixo no seu navegador para autenticar:\n")
    print(f"  {url}\n")
    print("Após autenticar, a sessão será salva localmente em credentials.json")
    print("=" * 80 + "\n")

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TRACK
    
    # Extrai o ID caso tenha passado URI completa ou URL
    if "spotify:track:" in target:
        track_id_str = target.split("spotify:track:")[-1]
    elif "spotify.com/track/" in target:
        track_id_str = target.split("spotify.com/track/")[-1].split("?")[0]
    else:
        track_id_str = target

    log.info("Iniciando spike com Track ID: %s", track_id_str)

    # 1. Autenticação via OAuth do librespot (ou credentials.json existente)
    log.info("Conectando sessão librespot...")
    session = Session.Builder().oauth(oauth_url_callback=auth_callback).create()
    log.info("Sessão autenticada com sucesso! Usuário: %s", session.username())

    # 2. Resolução do Track ID
    spotify_id = TrackId.from_base62(track_id_str)
    
    # 3. Solicitação do stream OGG
    quality = VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH)
    log.info("Obtendo stream de áudio do Spotify (VERY_HIGH)...")
    content = session.content_feeder().load(spotify_id, quality, False, None)

    # 4. Gravação do stream no arquivo local
    out_file = Path(f"track_{track_id_str}.ogg")
    log.info("Salvando stream direto em: %s", out_file)
    
    raw_stream = content.input_stream.stream()
    total_bytes = 0
    with open(out_file, "wb") as f:
        while True:
            chunk = raw_stream.read(65536)
            if not chunk:
                break
            f.write(chunk)
            total_bytes += len(chunk)

    size_mb = out_file.stat().st_size / (1024 * 1024)
    log.info("Download concluído com sucesso!")
    print("\n" + "=" * 60)
    print("RESULTADO DO SPIKE:")
    print(f"  Arquivo gerado : {out_file.resolve()}")
    print(f"  Tamanho        : {size_mb:.2f} MB ({total_bytes} bytes)")
    print(f"  Formato        : OGG Vorbis nativo Spotify")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
