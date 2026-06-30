from pymongo import MongoClient
import time
import json

client = MongoClient("mongodb://localhost:27017")
db = client["european_soccer"]

def run_query(name, collection, pipeline):
    print(f"\n{'='*60}")
    print(f"Upit: {name}")
    print('='*60)
    start = time.time()
    results = list(db[collection].aggregate(pipeline))
    elapsed = (time.time() - start) * 1000
    print(f"Vreme izvrsavanja: {elapsed:.2f} ms")
    print(f"Broj rezultata: {len(results)}")
    print("Rezultati:")
    for r in results[:10]:
        print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
    return elapsed

TARGET_PLAYER = "Lionel Messi"

# ============================================================
# Upit 1: Top 20 mladih igraca sa najvecim potencijalom
# Optimizacija: latest_attrs.potential + birth_year su denormalizovani
# Nema $unwind, koristi se indeks na (birth_year, latest_attrs.potential)
# ============================================================
pipeline_1 = [
    {
        "$match": {
            "birth_year": {"$gte": 1993},
            "latest_attrs.potential": {"$ne": None}
        }
    },
    {
        "$project": {
            "player_name": 1,
            "birthday": 1,
            "height": 1,
            "weight": 1,
            "latest_potential": "$latest_attrs.potential",
            "latest_overall": "$latest_attrs.overall_rating",
            "latest_date": "$latest_attrs.date",
            "potential_gap": {
                "$subtract": ["$latest_attrs.potential", "$latest_attrs.overall_rating"]
            }
        }
    },
    {"$sort": {"latest_potential": -1}},
    {"$limit": 20}
]

# ============================================================
# Upit 2: Igraci sa najvecim napretkom u overall_rating
# Optimizacija: rating_growth je preracunato polje
# Nema $unwind, koristi se indeks na rating_growth
# ============================================================
pipeline_2 = [
    {
        "$match": {
            "rating_growth": {"$ne": None}
        }
    },
    {
        "$project": {
            "player_name": 1,
            "first_rating": "$first_overall_rating",
            "last_rating": "$last_overall_rating",
            "rating_growth": 1,
        }
    },
    {"$sort": {"rating_growth": -1}},
    {"$limit": 20}
]

# ============================================================
# Upit 3: Korelacija atributa i overall_rating
# Isti pristup (mora $unwind), ali indeks na overall_rating pomaze
# ============================================================
pipeline_3 = [
    {"$unwind": "$attributes"},
    {"$match": {
        "attributes.overall_rating": {"$ne": None},
        "attributes.dribbling": {"$ne": None},
        "attributes.finishing": {"$ne": None},
        "attributes.short_passing": {"$ne": None},
        "attributes.sprint_speed": {"$ne": None},
        "attributes.stamina": {"$ne": None},
        "attributes.strength": {"$ne": None},
    }},
    {
        "$bucket": {
            "groupBy": "$attributes.overall_rating",
            "boundaries": [40, 55, 65, 75, 85, 100],
            "default": "Ostalo",
            "output": {
                "count": {"$sum": 1},
                "avg_dribbling":     {"$avg": "$attributes.dribbling"},
                "avg_finishing":     {"$avg": "$attributes.finishing"},
                "avg_short_passing": {"$avg": "$attributes.short_passing"},
                "avg_sprint_speed":  {"$avg": "$attributes.sprint_speed"},
                "avg_stamina":       {"$avg": "$attributes.stamina"},
                "avg_strength":      {"$avg": "$attributes.strength"},
                "avg_vision":        {"$avg": "$attributes.vision"},
            }
        }
    },
    {
        "$project": {
            "rating_group": "$_id",
            "count": 1,
            "avg_dribbling":     {"$round": ["$avg_dribbling", 1]},
            "avg_finishing":     {"$round": ["$avg_finishing", 1]},
            "avg_short_passing": {"$round": ["$avg_short_passing", 1]},
            "avg_sprint_speed":  {"$round": ["$avg_sprint_speed", 1]},
            "avg_stamina":       {"$round": ["$avg_stamina", 1]},
            "avg_strength":      {"$round": ["$avg_strength", 1]},
            "avg_vision":        {"$round": ["$avg_vision", 1]},
        }
    }
]

# ============================================================
# Upit 4: Slicni igraci za Mesija
# Optimizacija: koristi latest_attrs umjesto $unwind + $group
# ============================================================
def get_target_latest_attrs(player_name):
    result = db["players"].find_one(
        {"player_name": player_name},
        {"latest_attrs": 1}
    )
    return result["latest_attrs"] if result else None

def build_pipeline_4(target_attrs):
    return [
        {
            "$match": {
                "player_name": {"$ne": TARGET_PLAYER},
                "latest_attrs.dribbling": {"$ne": None}
            }
        },
        {
            "$project": {
                "player_name": 1,
                "avg_overall": "$latest_attrs.overall_rating",
                "similarity_score": {
                    "$add": [
                        {"$abs": {"$subtract": [{"$ifNull": ["$latest_attrs.dribbling", 0]},     target_attrs["dribbling"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$latest_attrs.finishing", 0]},     target_attrs["finishing"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$latest_attrs.vision", 0]},        target_attrs["vision"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$latest_attrs.short_passing", 0]}, target_attrs["short_passing"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$latest_attrs.ball_control", 0]},  target_attrs["ball_control"]]}},
                    ]
                }
            }
        },
        {"$sort": {"similarity_score": 1}},
        {"$limit": 10},
        {
            "$project": {
                "player_name": 1,
                "avg_overall": 1,
                "similarity_score": {"$round": ["$similarity_score", 1]}
            }
        }
    ]

# ============================================================
# Upit 5: Potcenjeni igraci
# Optimizacija: latest_attrs + birth_year denormalizovani
# Koristi kompozitni indeks
# ============================================================
pipeline_5 = [
    {
        "$match": {
            "birth_year": {"$gte": 1990},
            "latest_attrs.potential": {"$gte": 80},
            "latest_attrs.overall_rating": {"$ne": None},
            "$expr": {
                "$gte": [
                    {"$subtract": ["$latest_attrs.potential", "$latest_attrs.overall_rating"]},
                    10
                ]
            }
        }
    },
    {
        "$project": {
            "player_name": 1,
            "birthday": 1,
            "latest_overall": "$latest_attrs.overall_rating",
            "latest_potential": "$latest_attrs.potential",
            "preferred_foot": "$latest_attrs.preferred_foot",
            "gap": {"$subtract": ["$latest_attrs.potential", "$latest_attrs.overall_rating"]}
        }
    },
    {"$sort": {"gap": -1}},
    {"$limit": 20}
]

if __name__ == "__main__":
    timings = {}

    timings["Upit 1 - Mladi igraci sa najvecim potencijalom"] = run_query(
        "Top 20 mladih igraca sa najvecim potencijalom (rodj. 1993+)",
        "players", pipeline_1
    )
    timings["Upit 2 - Igraci sa najvecim napretkom u ratingu"] = run_query(
        "Top 20 igraca po rastu overall_rating",
        "players", pipeline_2
    )
    timings["Upit 3 - Korelacija atributa i overall_rating"] = run_query(
        "Prosjecne vrijednosti atributa po grupama overall_rating",
        "players", pipeline_3
    )
    target_attrs = get_target_latest_attrs(TARGET_PLAYER)
    pipeline_4 = build_pipeline_4(target_attrs)
    timings["Upit 4 - Slicni igraci Mesiju"] = run_query(
        f"10 igraca najslicnijih igracu: {TARGET_PLAYER}",
        "players", pipeline_4
    )
    timings["Upit 5 - Potcenjeni igraci"] = run_query(
        "Potcenjeni igraci (potential >= 80, gap >= 10, rodj. 1990+)",
        "players", pipeline_5
    )

    print("\n" + "="*60)
    print("PREGLED VREMENA IZVRSAVANJA (v2 - sa optimizacijom)")
    print("="*60)
    for name, t in timings.items():
        print(f"  {name}: {t:.2f} ms")

    client.close()
