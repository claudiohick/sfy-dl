# spotify_media

Módulo Python independente, assíncrono e desacoplado para busca de metadados e download de áudio **diretamente da infraestrutura do Spotify** (sem intermediários como YouTube, YouTube Music ou SoundCloud).

---

## Arquitetura

O módulo é estruturado com separação estrita de responsabilidades:

```text
spotify_media/
├── __init__.py               # Exporta SpotifyMedia, Track, SearchResult, Backends e Erros
├── __main__.py               # CLI de testes (search e download)
├── api.py                    # Interface pública de alto nível (SpotifyMedia)
├── errors.py                 # Hierarquia de exceções explícitas
│
├── client/
│   ├── __init__.py
│   ├── auth.py               # Client Credentials Flow para Web API (busca/metadata)
│   ├── search.py             # Cliente de busca e resolução de faixas
│   └── playback.py           # Sessão librespot persistente com retry e backoff
│
├── models/
│   ├── __init__.py
│   ├── track.py              # Dataclass Track com normalização de URI/ID
│   └── search_result.py      # Dataclass SearchResult iterável
│
├── backends/
│   ├── __init__.py
│   └── spotify_playback.py   # Protocolo PlaybackBackend e implementação Librespot
│
└── storage/
    ├── __init__.py
    └── output.py             # Resolução de caminhos e nomes de arquivos
```

---

## Instalação e Dependências

Requer **Python 3.10+** e um ambiente isolado com `uv` ou `venv`.

```bash
# Criar ambiente virtual
uv venv

# Instalar dependências
uv pip install -e .

# Instalar dependências de desenvolvimento/testes
uv pip install -e ".[dev]"
```

### Dependências principais:
* `librespot>=0.0.10`: Conexão com o protocolo Spotify Connect e descriptografia do stream Shannon.
* `httpx>=0.27.0`: Cliente assíncrono para a Spotify Web API (busca e metadados).

---

## Configuração e Autenticação

São necessários dois planos de autenticação:

1. **Busca e Metadados (Web API):**
   Crie um aplicativo em [developer.spotify.com](https://developer.spotify.com/dashboard) e adicione ao `.env`:
   ```ini
   SPOTIFY_CLIENT_ID=seu_client_id
   SPOTIFY_CLIENT_SECRET=seu_client_secret
   ```

2. **Playback e Áudio Direto (Sessão librespot):**
   O módulo utiliza autenticação **OAuth oficial não-interativa** persistida em `credentials.json`.
   
   * **Primeira autenticação (Setup inicial):**
     Execute uma vez para abrir a URL oficial de login no navegador e gerar o `credentials.json`:
     ```bash
     .venv/bin/python spike_download.py
     ```
   * **Execuções posteriores (Headless / Bot):**
     O módulo lê automaticamente o `credentials.json` e renova os tokens em segundo plano sem qualquer intervenção manual.

---

## Uso via Python

```python
import asyncio
from spotify_media import SpotifyMedia

async def main():
    # Inicializa cliente (carrega automaticamente .env e credentials.json)
    spotify = SpotifyMedia()

    # 1. Pesquisa por termo
    tracks = await spotify.search("Pink Floyd Comfortably Numb", limit=5)
    for track in tracks:
        print(f"{track.id} - {track.primary_artist} - {track.title} ({track.duration_ms}ms)")

    # 2. Download do áudio diretamente do Spotify
    track_id = tracks[0].id
    file_path = await spotify.download(track_id, output_dir="./downloads")
    print(f"Áudio salvo em: {file_path}")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Uso via CLI (Testes e Diagnóstico)

### 1. Pesquisar faixas:
```bash
python -m spotify_media search "Queen Bohemian Rhapsody" --limit 3
```

### 2. Baixar por Track ID / URI:
```bash
python -m spotify_media download 2JiDi0qAXsPwhPqA2qaKGt --output-dir downloads/
```

### 3. Pesquisar e baixar o primeiro resultado:
```bash
python -m spotify_media download --query "Dire Straits Sultans of Swing" --result 1 --output-dir downloads/
```

---

## Formato e Qualidade do Áudio

* **Formato:** OGG Vorbis (`.ogg`) nativo extraído diretamente do CDN oficial (`audio-cf.spotifycdn.com`).
* **Taxa de bits:** ~320 kbps (Very High) para contas Premium.
* **Taxa de amostragem:** 44.100 Hz estéreo.
* **Integridade:** Sem re-encoding ou compressão com perdas adicionais.

---

## Testes

Executar todos os testes unitários e de integração com pytest:

```bash
.venv/bin/pytest -v
```

---

## Limitações e Observações Técnicas

1. **Conta Premium:** O download direto em qualidade alta (320 kbps) requer conta com plano Spotify Premium ativo.
2. **Sem Lossless/FLAC:** O Spotify protege streams lossless com DRM PlayPlay proprietário inacessível via clientes abertos. O formato OGG Vorbis 320 kbps é a qualidade máxima disponível.
3. **Resiliência:** O `SpotifyPlaybackSession` inclui retries com backoff exponencial para contornar access points temporariamente fechados retornados pelo `apresolve.spotify.com`.
