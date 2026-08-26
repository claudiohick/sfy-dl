import { SpotifySidecarClient } from './spotify_client.mjs';

async function main() {
  const client = new SpotifySidecarClient('http://127.0.0.1:8000');
  
  console.log('1. Checando saúde do sidecar...');
  const ok = await client.checkHealth();
  console.log('Saúde:', ok ? '✅ Online' : '❌ Offline');

  if (!ok) return;

  console.log('\n2. Buscando por "AC/DC Back in Black"...');
  const tracks = await client.search('AC/DC Back in Black', 3);
  tracks.forEach((t, i) => {
    console.log(`  ${i + 1}. ${t.artists.join(', ')} - ${t.title} (${t.id})`);
  });

  if (tracks.length > 0) {
    const selected = tracks[0];
    console.log(`\n3. Baixando "${selected.title}" via micro-serviço...`);
    const res = await client.download(selected.id, 'downloads');
    console.log('✅ Download concluído:');
    console.log(`   Caminho: ${res.file_path}`);
    console.log(`   Tamanho: ${res.size_mb} MB (${res.size_bytes} bytes)`);
  }
}

main().catch(console.error);
