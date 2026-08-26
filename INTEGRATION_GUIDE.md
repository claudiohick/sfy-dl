# Guia Rápido de Integração: Spotify Media Sidecar (para Bots em Node.js/TS)

Este documento foi preparado para qualquer agente ou desenvolvedor que for plugar o serviço de **busca e download direto do Spotify** no bot principal em Node.js / TypeScript.

---

## 1. Como Iniciar o Serviço

Na raiz do repositório `/media/hickstein/data1/sfy-dl`:

```bash
./start_server.sh
```

Ou usando PM2 no servidor do bot:
```bash
pm2 start ./start_server.sh --name spotify-sidecar
```

O micro-serviço iniciará por padrão em `http://127.0.0.1:8000`.

---

## 2. Pré-requisitos no Ambiente do Sidecar

1. **Credenciais da Web API:** Arquivo `.env` contendo:
   ```ini
   SPOTIFY_CLIENT_ID=seu_client_id
   SPOTIFY_CLIENT_SECRET=seu_client_secret
   ```
2. **Sessão Spotify:** Arquivo `credentials.json` na raiz (já gerado e renovável automaticamente pelo `librespot`).

---

## 3. Como Usar no Bot (Node.js / TypeScript)

Copie o arquivo [`spotify_client.ts`](./spotify_client.ts) para o projeto do seu bot.

### Exemplo de Uso Completo:

```typescript
import { SpotifySidecarClient } from './spotify_client';

// 1. Instancia o cliente apontando para o sidecar local
const spotify = new SpotifySidecarClient('http://127.0.0.1:8000');

// 2. Fluxo de Busca por Termo (ex: quando o usuário digita "/spotify Linkin Park Numb")
export async function handleSearch(query: string) {
  const tracks = await spotify.search(query, 5);
  
  return tracks.map((t, idx) => ({
    index: idx + 1,
    id: t.id,
    title: t.title,
    artist: t.artists.join(', '),
    album: t.album,
    durationMs: t.duration_ms,
    coverUrl: t.cover_url,
  }));
}

// 3. Fluxo de Download Direto (ex: quando o usuário escolhe a faixa)
export async function handleDownload(trackId: string) {
  // Baixa o arquivo nativo OGG Vorbis 320kbps direto dos servidores do Spotify
  const result = await spotify.download(trackId, './downloads');
  
  console.log(`Arquivo salvo em: ${result.file_path}`);
  console.log(`Tamanho: ${result.size_mb} MB`);
  
  return result.file_path; // Use este caminho para enviar o áudio no Telegram/Discord
}
```

---

## 4. Endpoints HTTP da API do Sidecar

| Método | Rota | Descrição | Exemplo de Parâmetros |
|---|---|---|---|
| `GET` | `/health` | Checagem de status | — |
| `GET` | `/search` | Pesquisa de músicas | `?q=Numb&limit=5` |
| `GET` | `/track/{track_id}` | Metadados de uma faixa | `/track/2nLtzopw4rPReszdYBJU6h` |
| `POST` | `/download/{track_id}` | Baixa e salva em disco | `/download/2nLtzopw4rPReszdYBJU6h` |
| `GET` | `/stream/{track_id}` | Streaming HTTP do áudio | `/stream/2nLtzopw4rPReszdYBJU6h` |

---

## 5. Formato de Saída

* **Extensão:** `.ogg` (OGG Vorbis)
* **Taxa de bits:** ~320 kbps (Qualidade máxima Spotify)
* **Taxa de amostragem:** 44.100 Hz estéreo
* **Origem:** Download direto do CDN oficial (`audio-cf.spotifycdn.com`), sem uso de YouTube, YouTube Music ou conversões intermediárias.
