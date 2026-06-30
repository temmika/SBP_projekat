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
# Upit 1: Top 10 timova po prosecnom broju golova po utakmici
# Optimizacija: indeks na home/away team_api_id
# ============================================================
pipeline_1 = [
    {
        "$facet": {
            "home": [
                {
                    "$group": {
                        "_id": "$home_team.team_api_id",
                        "total_goals": {"$sum": "$home_team.goals"},
                        "matches": {"$sum": 1}
                    }
                }
            ],
            "away": [
                {
                    "$group": {
                        "_id": "$away_team.team_api_id",
                        "total_goals": {"$sum": "$away_team.goals"},
                        "matches": {"$sum": 1}
                    }
                }
            ]
        }
    },
    {"$project": {"combined": {"$concatArrays": ["$home", "$away"]}}},
    {"$unwind": "$combined"},
    {
        "$group": {
            "_id": "$combined._id",
            "total_goals": {"$sum": "$combined.total_goals"},
            "total_matches": {"$sum": "$combined.matches"}
        }
    },
    {
        "$lookup": {
            "from": "teams",
            "localField": "_id",
            "foreignField": "_id",
            "as": "team_info"
        }
    },
    {"$unwind": "$team_info"},
    {
        "$project": {
            "team_name": "$team_info.team_long_name",
            "total_goals": 1,
            "total_matches": 1,
            "avg_goals_per_match": {"$round": [{"$divide": ["$total_goals", "$total_matches"]}, 2]}
        }
    },
    {"$sort": {"avg_goals_per_match": -1}},
    {"$limit": 10}
]

# ============================================================
# Upit 2: Za svaku ligu pronaci sezonu sa najvise golova
# Optimizacija: preracunato polje total_goals + indeks na league+season
# ============================================================
pipeline_2 = [
    {
        "$group": {
            "_id": {
                "league": "$league.name",
                "country": "$league.country",
                "season": "$season"
            },
            "total_goals": {"$sum": "$total_goals"},
            "total_matches": {"$sum": 1}
        }
    },
    {
        "$project": {
            "league": "$_id.league",
            "country": "$_id.country",
            "season": "$_id.season",
            "total_goals": 1,
            "total_matches": 1,
            "avg_goals_per_match": {
                "$round": [{"$divide": ["$total_goals", "$total_matches"]}, 2]
            }
        }
    },
    {"$sort": {"league": 1, "total_goals": -1}},
    {
        "$group": {
            "_id": "$league",
            "country": {"$first": "$country"},
            "best_season": {"$first": "$season"},
            "total_goals": {"$first": "$total_goals"},
            "total_matches": {"$first": "$total_matches"},
            "avg_goals_per_match": {"$first": "$avg_goals_per_match"}
        }
    },
    {"$sort": {"total_goals": -1}}
]

# ============================================================
# Upit 3: Top 15 timova po win/loss ratio
# Optimizacija: win_result polje + indeks na win_result+team_api_id
# ============================================================
pipeline_3 = [
    {
        "$facet": {
            "home_wins": [
                {"$match": {"win_result": "home"}},
                {"$group": {"_id": "$home_team.team_api_id", "count": {"$sum": 1}}}
            ],
            "home_losses": [
                {"$match": {"win_result": "away"}},
                {"$group": {"_id": "$home_team.team_api_id", "count": {"$sum": 1}}}
            ],
            "away_wins": [
                {"$match": {"win_result": "away"}},
                {"$group": {"_id": "$away_team.team_api_id", "count": {"$sum": 1}}}
            ],
            "away_losses": [
                {"$match": {"win_result": "home"}},
                {"$group": {"_id": "$away_team.team_api_id", "count": {"$sum": 1}}}
            ],
            "home_total": [
                {"$group": {"_id": "$home_team.team_api_id", "count": {"$sum": 1}}}
            ],
            "away_total": [
                {"$group": {"_id": "$away_team.team_api_id", "count": {"$sum": 1}}}
            ]
        }
    },
    {
        "$project": {
            "all": {
                "$concatArrays": [
                    {"$map": {"input": "$home_wins",   "as": "x", "in": {"_id": "$$x._id", "wins": "$$x.count", "losses": 0, "matches": 0}}},
                    {"$map": {"input": "$away_wins",   "as": "x", "in": {"_id": "$$x._id", "wins": "$$x.count", "losses": 0, "matches": 0}}},
                    {"$map": {"input": "$home_losses", "as": "x", "in": {"_id": "$$x._id", "wins": 0, "losses": "$$x.count", "matches": 0}}},
                    {"$map": {"input": "$away_losses", "as": "x", "in": {"_id": "$$x._id", "wins": 0, "losses": "$$x.count", "matches": 0}}},
                    {"$map": {"input": "$home_total",  "as": "x", "in": {"_id": "$$x._id", "wins": 0, "losses": 0, "matches": "$$x.count"}}},
                    {"$map": {"input": "$away_total",  "as": "x", "in": {"_id": "$$x._id", "wins": 0, "losses": 0, "matches": "$$x.count"}}}
                ]
            }
        }
    },
    {"$unwind": "$all"},
    {
        "$group": {
            "_id": "$all._id",
            "total_wins": {"$sum": "$all.wins"},
            "total_losses": {"$sum": "$all.losses"},
            "total_matches": {"$sum": "$all.matches"}
        }
    },
    {"$match": {"total_matches": {"$gte": 50}}},
    {
        "$project": {
            "total_wins": 1,
            "total_losses": 1,
            "total_matches": 1,
            "win_ratio": {
                "$round": [
                    {"$cond": [
                        {"$eq": ["$total_losses", 0]},
                        "$total_wins",
                        {"$divide": ["$total_wins", "$total_losses"]}
                    ]},
                    2
                ]
            }
        }
    },
    {
        "$lookup": {
            "from": "teams",
            "localField": "_id",
            "foreignField": "_id",
            "as": "team_info"
        }
    },
    {"$unwind": "$team_info"},
    {
        "$project": {
            "team_name": "$team_info.team_long_name",
            "total_wins": 1,
            "total_losses": 1,
            "total_matches": 1,
            "win_ratio": 1
        }
    },
    {"$sort": {"win_ratio": -1}},
    {"$limit": 15}
]

# ============================================================
# Upit 4: Uticaj stila igre na prosjecan broj golova
# Optimizacija: stil igre denormalizovan u Match, nema $lookup
#               + indeks na home_team.play_style.buildUpPlaySpeedClass
# ============================================================
pipeline_4 = [
    {"$match": {"home_team.play_style.buildUpPlaySpeedClass": {"$ne": None}}},
    {
        "$group": {
            "_id": "$home_team.play_style.buildUpPlaySpeedClass",
            "avg_home_goals": {"$avg": "$home_team.goals"},
            "avg_away_goals": {"$avg": "$away_team.goals"},
            "total_matches": {"$sum": 1}
        }
    },
    {
        "$project": {
            "play_style": "$_id",
            "avg_home_goals": {"$round": ["$avg_home_goals", 2]},
            "avg_away_goals": {"$round": ["$avg_away_goals", 2]},
            "total_matches": 1
        }
    },
    {"$sort": {"avg_home_goals": -1}}
]

# ============================================================
# Upit 5: Top 10 timova sa najvise domacih pobeda
# Optimizacija: win_result polje + indeks na win_result+home_team.team_api_id
# ============================================================
pipeline_5 = [
    {"$match": {"win_result": "home"}},
    {
        "$group": {
            "_id": {
                "team": "$home_team.team_api_id",
                "season": "$season"
            },
            "wins": {"$sum": 1}
        }
    },
    {
        "$group": {
            "_id": "$_id.team",
            "best_season": {"$first": "$_id.season"},
            "max_home_wins": {"$max": "$wins"},
            "total_home_wins_all_seasons": {"$sum": "$wins"}
        }
    },
    {
        "$lookup": {
            "from": "teams",
            "localField": "_id",
            "foreignField": "_id",
            "as": "team_info"
        }
    },
    {"$unwind": "$team_info"},
    {
        "$project": {
            "team_name": "$team_info.team_long_name",
            "best_season": 1,
            "max_home_wins": 1,
            "total_home_wins_all_seasons": 1
        }
    },
    {"$sort": {"total_home_wins_all_seasons": -1}},
    {"$limit": 10}
]

if __name__ == "__main__":
    timings = {}

    timings["Upit 1 - Top 10 timova po proseku golova"] = run_query(
        "Top 10 timova po prosecnom broju golova po utakmici",
        "matches", pipeline_1
    )
    timings["Upit 2 - Najgolovima sezona po ligi"] = run_query(
        "Za svaku ligu - sezona sa najvise golova",
        "matches", pipeline_2
    )
    timings["Upit 3 - Top 15 timova po win/loss ratio"] = run_query(
        "Top 15 timova po odnosu pobeda i poraza (min. 50 utakmica)",
        "matches", pipeline_3
    )
    timings["Upit 4 - Uticaj stila igre na golove"] = run_query(
        "Uticaj stila igre (brzina napada) na prosjecan broj golova",
        "matches", pipeline_4
    )
    timings["Upit 5 - Timovi sa najvise domacih pobeda"] = run_query(
        "Top 10 timova sa najvise domacih pobeda (ukupno i po sezoni)",
        "matches", pipeline_5
    )

    print("\n" + "="*60)
    print("PREGLED VREMENA IZVRSAVANJA (v2 - sa optimizacijom)")
    print("="*60)
    for name, t in timings.items():
        print(f"  {name}: {t:.2f} ms")

    client.close()
