export class SpotifySidecarClient {
  constructor(baseUrl = "http://127.0.0.1:8000") {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  async checkHealth() {
    try {
      const res = await fetch(`${this.baseUrl}/health`);
      return res.ok;
    } catch {
      return false;
    }
  }

  async search(query, limit = 5) {
    const url = new URL(`${this.baseUrl}/search`);
    url.searchParams.set("q", query);
    url.searchParams.set("limit", String(limit));

    const res = await fetch(url.toString());
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify Search failed (${res.status}): ${err}`);
    }
    const data = await res.json();
    return data.tracks;
  }

  async getTrack(trackId) {
    const res = await fetch(`${this.baseUrl}/track/${encodeURIComponent(trackId)}`);
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify GetTrack failed (${res.status}): ${err}`);
    }
    return await res.json();
  }

  async download(trackId, outputDir) {
    const url = new URL(`${this.baseUrl}/download/${encodeURIComponent(trackId)}`);
    if (outputDir) {
      url.searchParams.set("output_dir", outputDir);
    }
    const res = await fetch(url.toString(), { method: "POST" });
    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Spotify Download failed (${res.status}): ${err}`);
    }
    return await res.json();
  }
}
