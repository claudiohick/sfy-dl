/**
 * Spotify Media Client para Node.js / TypeScript
 *
 * Cliente HTTP tipado para se comunicar com o microserviço FastAPI sidecar.
 */

export interface Track {
  id: string;
  uri: string;
  title: string;
  artists: string[];
  album: string | null;
  duration_ms: number;
  cover_url: string | null;
}

export interface SearchResponse {
  query: string;
  total: number;
  tracks: Track[];
}

export interface DownloadResponse {
  track_id: string;
  file_path: string;
  filename: string;
  size_bytes: number;
  size_mb: number;
}

export class SpotifySidecarClient {
  private baseUrl: string;

  constructor(baseUrl: string = "http://127.0.0.1:8000") {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  /**
   * Verifica se o microserviço Python está ativo e respondendo.
   */
  async checkHealth(): Promise<boolean> {
    try {
      const res = await fetch(`${this.baseUrl}/health`);
      return res.ok;
    } catch {
      return false;
    }
  }

  /**
   * Pesquisa faixas no Spotify por termo.
   */
  async search(query: string, limit: number = 5): Promise<Track[]> {
    const url = new URL(`${this.baseUrl}/search`);
    url.searchParams.set("q", query);
    url.searchParams.set("limit", String(limit));

    const res = await fetch(url.toString());
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify Search failed (${res.status}): ${err}`);
    }

    const data = (await res.json()) as SearchResponse;
    return data.tracks;
  }

  /**
   * Obtém metadados de uma faixa específica por ID ou URI.
   */
  async getTrack(trackId: string): Promise<Track> {
    const res = await fetch(`${this.baseUrl}/track/${encodeURIComponent(trackId)}`);
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify GetTrack failed (${res.status}): ${err}`);
    }
    return (await res.json()) as Track;
  }

  /**
   * Baixa a faixa diretamente dos servidores do Spotify e retorna o caminho do arquivo local.
   */
  async download(trackId: string, outputDir?: string): Promise<DownloadResponse> {
    const url = new URL(`${this.baseUrl}/download/${encodeURIComponent(trackId)}`);
    if (outputDir) {
      url.searchParams.set("output_dir", outputDir);
    }

    const res = await fetch(url.toString(), { method: "POST" });
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify Download failed (${res.status}): ${err}`);
    }

    return (await res.json()) as DownloadResponse;
  }
}
