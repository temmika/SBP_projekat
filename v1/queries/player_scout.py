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

# ============================================================
# Upit 1: Top 20 mladih igraca sa najvecim potencijalom
# (ispod 23 godine, uzima najnoviji zapis atributa)
# ============================================================
pipeline_1 = [
    {"$unwind": "$attributes"},
    {
        "$sort": {"attributes.date": -1}
    },
    {
        "$group": {
            "_id": "$_id",
            "player_name": {"$first": "$player_name"},
            "birthday": {"$first": "$birthday"},
            "height": {"$first": "$height"},
            "weight": {"$first": "$weight"},
            "latest_potential": {"$first": "$attributes.potential"},
            "latest_overall": {"$first": "$attributes.overall_rating"},
            "latest_date": {"$first": "$attributes.date"},
        }
    },
    {
        "$addFields": {
            "birth_year": {"$toInt": {"$substr": ["$birthday", 0, 4]}}
        }
    },
    {
        "$match": {
            "birth_year": {"$gte": 1993},
            "latest_potential": {"$ne": None}
        }
    },
    {
        "$project": {
            "player_name": 1,
            "birthday": 1,
            "height": 1,
            "weight": 1,
            "latest_potential": 1,
            "latest_overall": 1,
            "latest_date": 1,
            "potential_gap": {"$subtract": ["$latest_potential", "$latest_overall"]}
        }
    },
    {"$sort": {"latest_potential": -1}},
    {"$limit": 20}
]

# ============================================================
# Upit 2: Igraci sa najvecim napretkom u overall_rating
# (razlika izmedju prvog i poslednjeg zapisa)
# ============================================================
pipeline_2 = [
    {"$unwind": "$attributes"},
    {"$match": {"attributes.overall_rating": {"$ne": None}}},
    {
        "$sort": {"attributes.date": 1}
    },
    {
        "$group": {
            "_id": "$_id",
            "player_name": {"$first": "$player_name"},
            "first_rating": {"$first": "$attributes.overall_rating"},
            "first_date": {"$first": "$attributes.date"},
            "last_rating": {"$last": "$attributes.overall_rating"},
            "last_date": {"$last": "$attributes.date"},
            "num_records": {"$sum": 1}
        }
    },
    {
        "$match": {"num_records": {"$gte": 3}}
    },
    {
        "$project": {
            "player_name": 1,
            "first_rating": 1,
            "first_date": 1,
            "last_rating": 1,
            "last_date": 1,
            "num_records": 1,
            "rating_growth": {"$subtract": ["$last_rating", "$first_rating"]}
        }
    },
    {"$sort": {"rating_growth": -1}},
    {"$limit": 20}
]

# ============================================================
# Upit 3: Korelacija kljucnih atributa sa overall_rating
# Grupise igrace po overall_rating i racuna prosek atributa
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
# Upit 4: Slicni igraci za zadatog igraca (Lionel Messi)
# Po prosjecnim vrijednostima: dribbling, finishing, vision,
# short_passing, ball_control
# Pristup: prvo dobavi Messijeve prosjecne atribute,
# pa ih upotrijebi kao literale u glavnom upitu
# ============================================================
TARGET_PLAYER = "Lionel Messi"

def get_player_avg_attrs(player_name):
    result = list(db["players"].aggregate([
        {"$match": {"player_name": player_name}},
        {"$unwind": "$attributes"},
        {"$match": {"attributes.dribbling": {"$ne": None}}},
        {
            "$group": {
                "_id": "$player_name",
                "avg_dribbling":     {"$avg": "$attributes.dribbling"},
                "avg_finishing":     {"$avg": "$attributes.finishing"},
                "avg_vision":        {"$avg": "$attributes.vision"},
                "avg_short_passing": {"$avg": "$attributes.short_passing"},
                "avg_ball_control":  {"$avg": "$attributes.ball_control"},
            }
        }
    ]))
    return result[0] if result else None

def build_pipeline_4(target_attrs):
    return [
        {"$unwind": "$attributes"},
        {"$match": {
            "attributes.dribbling": {"$ne": None},
            "attributes.overall_rating": {"$ne": None}
        }},
        {
            "$group": {
                "_id": "$_id",
                "player_name":       {"$first": "$player_name"},
                "avg_dribbling":     {"$avg": "$attributes.dribbling"},
                "avg_finishing":     {"$avg": "$attributes.finishing"},
                "avg_vision":        {"$avg": "$attributes.vision"},
                "avg_short_passing": {"$avg": "$attributes.short_passing"},
                "avg_ball_control":  {"$avg": "$attributes.ball_control"},
                "avg_overall":       {"$avg": "$attributes.overall_rating"},
            }
        },
        {"$match": {"player_name": {"$ne": TARGET_PLAYER}}},
        {
            "$project": {
                "player_name": 1,
                "avg_overall": 1,
                "similarity_score": {
                    "$add": [
                        {"$abs": {"$subtract": [{"$ifNull": ["$avg_dribbling", 0]},     target_attrs["avg_dribbling"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$avg_finishing", 0]},     target_attrs["avg_finishing"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$avg_vision", 0]},        target_attrs["avg_vision"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$avg_short_passing", 0]}, target_attrs["avg_short_passing"]]}},
                        {"$abs": {"$subtract": [{"$ifNull": ["$avg_ball_control", 0]},  target_attrs["avg_ball_control"]]}},
                    ]
                }
            }
        },
        {"$sort": {"similarity_score": 1}},
        {"$limit": 10},
        {
            "$project": {
                "player_name": 1,
                "avg_overall": {"$round": ["$avg_overall", 1]},
                "similarity_score": {"$round": ["$similarity_score", 1]}
            }
        }
    ]

# ============================================================
# Upit 5: Potcenjeni igraci - visok potencijal, nizak overall
# potential >= 80, razlika potential - overall >= 10
# Mladi igraci (rodjeni 1990+)
# ============================================================
pipeline_5 = [
    {"$unwind": "$attributes"},
    {"$match": {
        "attributes.overall_rating": {"$ne": None},
        "attributes.potential": {"$ne": None}
    }},
    {
        "$sort": {"attributes.date": -1}
    },
    {
        "$group": {
            "_id": "$_id",
            "player_name": {"$first": "$player_name"},
            "birthday":    {"$first": "$birthday"},
            "latest_overall":   {"$first": "$attributes.overall_rating"},
            "latest_potential": {"$first": "$attributes.potential"},
            "preferred_foot":   {"$first": "$attributes.preferred_foot"},
        }
    },
    {
        "$addFields": {
            "birth_year": {"$toInt": {"$substr": ["$birthday", 0, 4]}},
            "gap": {"$subtract": ["$latest_potential", "$latest_overall"]}
        }
    },
    {
        "$match": {
            "latest_potential": {"$gte": 80},
            "gap": {"$gte": 10},
            "birth_year": {"$gte": 1990}
        }
    },
    {
        "$project": {
            "player_name": 1,
            "birthday": 1,
            "latest_overall": 1,
            "latest_potential": 1,
            "preferred_foot": 1,
            "gap": 1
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
    target_attrs = get_player_avg_attrs(TARGET_PLAYER)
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
    print("PREGLED VREMENA IZVRSAVANJA (v1 - bez optimizacije)")
    print("="*60)
    for name, t in timings.items():
        print(f"  {name}: {t:.2f} ms")

    client.close()
