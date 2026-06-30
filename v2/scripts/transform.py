"""
V2 šema transformacija:
- Denormalizuje stil igre tima direktno u svaki Match dokument
  (eliminise $lookup u upitu 4)
- Dodaje preračunato polje total_goals u Match
  (eliminise $add u upitu 2)
- Dodaje win_result polje ('home'/'away'/'draw')
  (eliminise $expr komparacije u upitima 3 i 5)
"""
from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "european_soccer"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

def build_team_style_map():
    """Za svaki tim uzima najnoviji zapis atributa i vraca mapu team_id -> stil."""
    teams = db["teams"].find({}, {"_id": 1, "attributes": 1})
    style_map = {}
    for t in teams:
        attrs = t.get("attributes", [])
        if attrs:
            latest = attrs[-1]
            style_map[t["_id"]] = {
                "buildUpPlaySpeedClass": latest.get("buildUpPlaySpeedClass"),
                "buildUpPlayPassingClass": latest.get("buildUpPlayPassingClass"),
                "defencePressureClass": latest.get("defencePressureClass"),
                "defenceAggressionClass": latest.get("defenceAggressionClass"),
            }
    return style_map

def transform_matches(style_map):
    matches = db["matches"].find({})
    bulk_ops = []
    count = 0

    for m in matches:
        home_id = m["home_team"]["team_api_id"]
        away_id = m["away_team"]["team_api_id"]
        home_goals = m["home_team"]["goals"] or 0
        away_goals = m["away_team"]["goals"] or 0

        if home_goals > away_goals:
            win_result = "home"
        elif away_goals > home_goals:
            win_result = "away"
        else:
            win_result = "draw"

        update = {
            "$set": {
                "total_goals": home_goals + away_goals,
                "win_result": win_result,
                "home_team.play_style": style_map.get(home_id, {}),
                "away_team.play_style": style_map.get(away_id, {}),
            }
        }
        bulk_ops.append((m["_id"], update))
        count += 1

        if len(bulk_ops) >= 1000:
            for _id, upd in bulk_ops:
                db["matches"].update_one({"_id": _id}, upd)
            print(f"  Processed {count} matches...")
            bulk_ops = []

    if bulk_ops:
        for _id, upd in bulk_ops:
            db["matches"].update_one({"_id": _id}, upd)
        print(f"  Processed {count} matches...")

def create_indexes():
    print("\nKreiram indekse...")

    # Indeksi za matches kolekciju
    db["matches"].create_index([("home_team.team_api_id", 1)])
    print("  [+] matches: home_team.team_api_id")

    db["matches"].create_index([("away_team.team_api_id", 1)])
    print("  [+] matches: away_team.team_api_id")

    db["matches"].create_index([("home_team.team_api_id", 1), ("season", 1)])
    print("  [+] matches: home_team.team_api_id + season")

    db["matches"].create_index([("away_team.team_api_id", 1), ("season", 1)])
    print("  [+] matches: away_team.team_api_id + season")

    db["matches"].create_index([("win_result", 1), ("home_team.team_api_id", 1)])
    print("  [+] matches: win_result + home_team.team_api_id")

    db["matches"].create_index([("win_result", 1), ("away_team.team_api_id", 1)])
    print("  [+] matches: win_result + away_team.team_api_id")

    db["matches"].create_index([("league.name", 1), ("season", 1)])
    print("  [+] matches: league.name + season")

    db["matches"].create_index([("home_team.play_style.buildUpPlaySpeedClass", 1)])
    print("  [+] matches: home_team.play_style.buildUpPlaySpeedClass")

    # Indeksi za teams kolekciju
    db["teams"].create_index([("team_long_name", 1)])
    print("  [+] teams: team_long_name")

    # Indeksi za players kolekciju
    db["players"].create_index([("attributes.overall_rating", -1)])
    print("  [+] players: attributes.overall_rating")

    db["players"].create_index([("attributes.potential", -1)])
    print("  [+] players: attributes.potential")

def main():
    print("Gradim mapu stilova igre timova...")
    style_map = build_team_style_map()
    print(f"  Ucitano {len(style_map)} timova")

    print("\nTransformisuem match dokumente...")
    transform_matches(style_map)

    create_indexes()

    print("\nProvera jednog dokumenta nakon transformacije:")
    sample = db["matches"].find_one({}, {
        "total_goals": 1,
        "win_result": 1,
        "home_team.play_style": 1,
        "away_team.play_style": 1
    })
    import json
    print(json.dumps(sample, indent=2, default=str))

    print("\nTransformacija i indeksiranje zavrseni!")
    client.close()

if __name__ == "__main__":
    main()
