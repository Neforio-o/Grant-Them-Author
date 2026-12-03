import pandas as pd
from flask import Flask, request, jsonify
from search import SongSearchEngine

app = Flask(__name__)

print("Загрузка базы и модели...")
df = pd.read_csv(
    "../data/songs_ready_90k_full.csv",
    usecols=["id", "title", "artist", "year", "lyrics_raw"]
).set_index("id")
engine = SongSearchEngine("../artifacts")
print("API готово: http://127.0.0.1:5000")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    return response


@app.route("/search", methods=["POST", "OPTIONS"])
def search():
    if request.method == "OPTIONS":
        return "", 204

    body = request.get_json(silent=True) or {}
    query = str(body.get("query", "")).strip()
    if not query:
        return jsonify({"results": []})

    matches = engine.search(query, top_k=5)
    results = []
    for song_id, score in matches:
        row = df.loc[song_id]
        year = int(row["year"]) if pd.notna(row["year"]) else None
        results.append({
            "id": int(song_id),
            "title": str(row["title"]),
            "artist": str(row["artist"]),
            "year": year,
            "lyrics": str(row["lyrics_raw"]) if pd.notna(row["lyrics_raw"]) else "",
            "score": round(score, 3),
        })
    return jsonify({"results": results})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)