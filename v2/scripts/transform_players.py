"""
V2 optimizacija za players kolekciju:
- Dodaje latest_attrs subdokument (poslednji zapis atributa) direktno na player
  -> eliminise $unwind + $sort + $group na 183k zapisa u upitima 1, 2, 5
- Dodaje rating_growth polje (last - first overall_rating)
  -> eliminise dvostruki prolaz kroz attributes u upitu 2
- Dodaje birth_year polje
  -> eliminise $substr + $toInt pri svakom dokumentu u upitima 1 i 5
"""
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
db = client["european_soccer"]

def transform_players():
    players = db["players"].find({})
    count = 0

    for p in players:
        attrs = p.get("attributes", [])

        latest = None
        first_rating = None
        last_rating = None
        rating_growth = None

        if attrs:
            sorted_attrs = sorted(attrs, key=lambda x: x.get("date", ""))
            latest = sorted_attrs[-1]
            ratings = [a["overall_rating"] for a in sorted_attrs if a.get("overall_rating") is not None]
            if len(ratings) >= 2:
                first_rating = ratings[0]
                last_rating = ratings[-1]
                rating_growth = last_rating - first_rating

        birth_year = None
        birthday = p.get("birthday", "")
        if birthday and len(birthday) >= 4:
            try:
                birth_year = int(birthday[:4])
            except ValueError:
                pass

        update = {
            "$set": {
                "birth_year": birth_year,
                "latest_attrs": {
                    "overall_rating": latest.get("overall_rating") if latest else None,
                    "potential": latest.get("potential") if latest else None,
                    "preferred_foot": latest.get("preferred_foot") if latest else None,
                    "dribbling": latest.get("dribbling") if latest else None,
                    "finishing": latest.get("finishing") if latest else None,
                    "vision": latest.get("vision") if latest else None,
                    "short_passing": latest.get("short_passing") if latest else None,
                    "ball_control": latest.get("ball_control") if latest else None,
                    "sprint_speed": latest.get("sprint_speed") if latest else None,
                    "stamina": latest.get("stamina") if latest else None,
                    "date": latest.get("date") if latest else None,
                } if latest else None,
                "first_overall_rating": first_rating,
                "last_overall_rating": last_rating,
                "rating_growth": rating_growth,
            }
        }

        db["players"].update_one({"_id": p["_id"]}, update)
        count += 1
        if count % 1000 == 0:
            print(f"  Processed {count} players...")

    print(f"  Processed {count} players total.")

def create_indexes():
    print("\nKreiram indekse za players...")

    db["players"].create_index([("latest_attrs.potential", -1)])
    print("  [+] players: latest_attrs.potential")

    db["players"].create_index([("latest_attrs.overall_rating", -1)])
    print("  [+] players: latest_attrs.overall_rating")

    db["players"].create_index([("birth_year", 1)])
    print("  [+] players: birth_year")

    db["players"].create_index([("rating_growth", -1)])
    print("  [+] players: rating_growth")

    db["players"].create_index([("birth_year", 1), ("latest_attrs.potential", -1)])
    print("  [+] players: birth_year + latest_attrs.potential")

    db["players"].create_index([("birth_year", 1), ("latest_attrs.overall_rating", 1), ("latest_attrs.potential", -1)])
    print("  [+] players: birth_year + overall + potential (potcenjeni)")

def main():
    print("Transformisuem player dokumente...")
    transform_players()
    create_indexes()

    print("\nProvera jednog dokumenta:")
    import json
    sample = db["players"].find_one({"player_name": "Lionel Messi"}, {
        "player_name": 1, "birth_year": 1,
        "latest_attrs": 1, "rating_growth": 1,
        "first_overall_rating": 1, "last_overall_rating": 1
    })
    print(json.dumps(sample, indent=2, default=str))
    print("\nTransformacija zavrsena!")
    client.close()

if __name__ == "__main__":
    main()
