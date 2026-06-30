from pymongo import MongoClient
import json

client = MongoClient("mongodb://localhost:27017")
db = client["european_soccer"]

def print_explain(name, collection, pipeline):
    print(f"\n{'='*60}")
    print(f"EXPLAIN: {name}")
    print('='*60)
    result = db.command(
        "aggregate", collection,
        pipeline=pipeline,
        explain=True
    )
    stages = result.get("stages", [])
    for i, stage in enumerate(stages):
        stage_name = list(stage.keys())[0]
        print(f"  Stage {i+1}: {stage_name}")
        if stage_name == "$cursor":
            cursor = stage["$cursor"]
            query_planner = cursor.get("queryPlanner", {})
            winning_plan = query_planner.get("winningPlan", {})
            print(f"    Winning plan: {json.dumps(winning_plan, indent=6)[:400]}")
            exec_stats = cursor.get("executionStats", {})
            if exec_stats:
                print(f"    Docs examined: {exec_stats.get('totalDocsExamined')}")
                print(f"    Docs returned: {exec_stats.get('totalDocsReturned')}")
                print(f"    Exec time ms:  {exec_stats.get('executionTimeMillis')}")

# Upit 4 - najsporiji, ima $lookup
pipeline_4_simple = [
    {
        "$lookup": {
            "from": "teams",
            "localField": "home_team.team_api_id",
            "foreignField": "_id",
            "as": "home_team_info"
        }
    },
    {"$unwind": "$home_team_info"},
    {
        "$project": {
            "home_goals": "$home_team.goals",
            "home_style": {"$arrayElemAt": ["$home_team_info.attributes.buildUpPlaySpeedClass", -1]}
        }
    },
    {"$match": {"home_style": {"$ne": None}}},
    {
        "$group": {
            "_id": "$home_style",
            "avg_home_goals": {"$avg": "$home_goals"},
            "total_matches": {"$sum": 1}
        }
    }
]

print("\n--- Analiza upita 4 (lookup bez indeksa) ---")
print_explain("Upit 4 - lookup na teams._id", "matches", pipeline_4_simple)

# Upit 5 - drugi najsporiji
pipeline_5_simple = [
    {"$match": {"$expr": {"$gt": ["$home_team.goals", "$away_team.goals"]}}},
    {
        "$group": {
            "_id": {"team": "$home_team.team_api_id", "season": "$season"},
            "wins": {"$sum": 1}
        }
    }
]

print("\n--- Analiza upita 5 (group bez indeksa) ---")
print_explain("Upit 5 - group po timu i sezoni", "matches", pipeline_5_simple)

print("\n\nZAKLJUCAK ANALIZE:")
print("-" * 60)
print("Upit 4 (7491ms): $lookup spaja 25.979 dokumenata bez indeksa")
print("  -> Resenje: denormalizovati stil igre direktno u Match dokument")
print("Upit 5 (5894ms): skenira sve dokumente za grupiranje")
print("  -> Resenje: indeks na (home_team.team_api_id, season, home_team.goals)")
print("Upiti 1,3 (564ms, 1440ms): $facet pravi vise prolaza")
print("  -> Resenje: indeksi na home/away team_api_id i goals")

client.close()
