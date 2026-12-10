const demoSongs = [
  { id: 1, title: "Too Funky", artist: "George Michael", year: 1992 },
  { id: 2, title: "On The Way", artist: "Chicago Gangsters", year: 1976 },
  { id: 3, title: "All Wound Up", artist: "She Wants Revenge", year: 2009 },
  { id: 4, title: "Chocolate", artist: "The 1975", year: 2013 },
  { id: 5, title: "Queer", artist: "Arca", year: 2021 },
].map((song) => ({ ...song, lyrics: "Текст песни пока недоступен" }));

export async function searchSongs(query) {
  const base = import.meta.env.VITE_API_BASE_URL;
  if (!base) {
    await new Promise((resolve) => setTimeout(resolve, 350));
    const q = query.toLowerCase();
    const matches = demoSongs.filter((song) =>
      `${song.title} ${song.artist}`.toLowerCase().includes(q),
    );
    return [...matches, ...demoSongs.filter((song) => !matches.includes(song))];
  }

  const response = await fetch(`${base.replace(/\/$/, "")}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const data = await response.json();
  if (!Array.isArray(data.results)) throw new Error("Invalid search response");
  return data.results;
}
