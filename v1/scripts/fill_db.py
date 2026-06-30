import sqlite3
from pymongo import MongoClient
from collections import defaultdict

SQLITE_PATH = "../../database.sqlite"
MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "european_soccer"

def fetch_all(cur, table):
    cur.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]

def load_countries(cur):
    return {r["id"]: r["name"] for r in fetch_all(cur, "Country")}

def load_leagues(cur, countries):
    rows = fetch_all(cur, "League")
    return [
        {
            "_id": r["id"],
            "name": r["name"],
            "country": countries.get(r["country_id"], "Unknown"),
        }
        for r in rows
    ]

def load_teams(cur):
    teams = {r["team_api_id"]: r for r in fetch_all(cur, "Team")}
    attrs = fetch_all(cur, "Team_Attributes")

    attrs_by_team = defaultdict(list)
    for a in attrs:
        attrs_by_team[a["team_api_id"]].append({
            "date": a["date"],
            "buildUpPlaySpeed": a["buildUpPlaySpeed"],
            "buildUpPlaySpeedClass": a["buildUpPlaySpeedClass"],
            "buildUpPlayPassing": a["buildUpPlayPassing"],
            "buildUpPlayPassingClass": a["buildUpPlayPassingClass"],
            "chanceCreationPassing": a["chanceCreationPassing"],
            "chanceCreationCrossing": a["chanceCreationCrossing"],
            "chanceCreationShooting": a["chanceCreationShooting"],
            "defencePressure": a["defencePressure"],
            "defencePressureClass": a["defencePressureClass"],
            "defenceAggression": a["defenceAggression"],
            "defenceAggressionClass": a["defenceAggressionClass"],
            "defenceTeamWidth": a["defenceTeamWidth"],
            "defenceTeamWidthClass": a["defenceTeamWidthClass"],
        })

    result = []
    for team_api_id, t in teams.items():
        result.append({
            "_id": team_api_id,
            "team_fifa_api_id": t["team_fifa_api_id"],
            "team_long_name": t["team_long_name"],
            "team_short_name": t["team_short_name"],
            "attributes": sorted(attrs_by_team[team_api_id], key=lambda x: x["date"]),
        })
    return result

def load_players(cur):
    players = {r["player_api_id"]: r for r in fetch_all(cur, "Player")}
    attrs = fetch_all(cur, "Player_Attributes")

    attrs_by_player = defaultdict(list)
    for a in attrs:
        attrs_by_player[a["player_api_id"]].append({
            "date": a["date"],
            "overall_rating": a["overall_rating"],
            "potential": a["potential"],
            "preferred_foot": a["preferred_foot"],
            "crossing": a["crossing"],
            "finishing": a["finishing"],
            "heading_accuracy": a["heading_accuracy"],
            "short_passing": a["short_passing"],
            "dribbling": a["dribbling"],
            "ball_control": a["ball_control"],
            "acceleration": a["acceleration"],
            "sprint_speed": a["sprint_speed"],
            "stamina": a["stamina"],
            "strength": a["strength"],
            "vision": a["vision"],
            "marking": a["marking"],
            "standing_tackle": a["standing_tackle"],
            "gk_diving": a["gk_diving"],
            "gk_handling": a["gk_handling"],
            "gk_reflexes": a["gk_reflexes"],
        })

    result = []
    for player_api_id, p in players.items():
        result.append({
            "_id": player_api_id,
            "player_fifa_api_id": p["player_fifa_api_id"],
            "player_name": p["player_name"],
            "birthday": p["birthday"],
            "height": p["height"],
            "weight": p["weight"],
            "attributes": sorted(attrs_by_player[player_api_id], key=lambda x: x["date"]),
        })
    return result

def load_matches(cur, leagues):
    league_map = {l["_id"]: l for l in leagues}
    rows = fetch_all(cur, "Match")

    result = []
    for m in rows:
        home_players = [m[f"home_player_{i}"] for i in range(1, 12) if m.get(f"home_player_{i}")]
        away_players = [m[f"away_player_{i}"] for i in range(1, 12) if m.get(f"away_player_{i}")]

        league = league_map.get(m["league_id"], {})

        result.append({
            "_id": m["match_api_id"],
            "season": m["season"],
            "stage": m["stage"],
            "date": m["date"],
            "league": {
                "league_id": m["league_id"],
                "name": league.get("name"),
                "country": league.get("country"),
            },
            "home_team": {
                "team_api_id": m["home_team_api_id"],
                "goals": m["home_team_goal"],
                "players": home_players,
            },
            "away_team": {
                "team_api_id": m["away_team_api_id"],
                "goals": m["away_team_goal"],
                "players": away_players,
            },
            "betting_odds": {
                "B365": {"H": m.get("B365H"), "D": m.get("B365D"), "A": m.get("B365A")},
                "BW":   {"H": m.get("BWH"),   "D": m.get("BWD"),   "A": m.get("BWA")},
            },
        })
    return result

def insert_batch(collection, docs, batch_size=1000):
    for i in range(0, len(docs), batch_size):
        collection.insert_many(docs[i:i+batch_size])
    print(f"  Inserted {len(docs)} documents into '{collection.name}'")

def main():
    print("Connecting to SQLite...")
    conn = sqlite3.connect(SQLITE_PATH)
    cur = conn.cursor()

    print("Connecting to MongoDB...")
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    # Drop existing collections
    for col in ["leagues", "teams", "players", "matches"]:
        db[col].drop()

    print("Loading countries...")
    countries = load_countries(cur)

    print("Loading leagues...")
    leagues = load_leagues(cur, countries)
    insert_batch(db["leagues"], leagues)

    print("Loading teams...")
    teams = load_teams(cur)
    insert_batch(db["teams"], teams)

    print("Loading players...")
    players = load_players(cur)
    insert_batch(db["players"], players)

    print("Loading matches...")
    matches = load_matches(cur, leagues)
    insert_batch(db["matches"], matches)

    conn.close()
    client.close()
    print("\nDone! Database populated successfully.")

if __name__ == "__main__":
    main()
