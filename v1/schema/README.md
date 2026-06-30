# V1 - Inicijalna logička šema

Inicijalna šema prati strukturu originalnog SQLite skupa podataka.
Podaci su organizovani u 4 kolekcije: `leagues`, `teams`, `players`, `matches`.

---

## leagues
```json
{
  "_id": 1,
  "name": "Belgium Jupiler League",
  "country": "Belgium"
}
```

---

## teams
```json
{
  "_id": 8634,
  "team_fifa_api_id": 241,
  "team_long_name": "FC Barcelona",
  "team_short_name": "BAR",
  "attributes": [
    {
      "date": "2010-02-22 00:00:00",
      "buildUpPlaySpeed": 60,
      "buildUpPlaySpeedClass": "Balanced",
      "buildUpPlayPassing": 70,
      "buildUpPlayPassingClass": "Mixed",
      "chanceCreationPassing": 68,
      "chanceCreationCrossing": 54,
      "chanceCreationShooting": 64,
      "defencePressure": 50,
      "defencePressureClass": "Medium",
      "defenceAggression": 47,
      "defenceAggressionClass": "Press",
      "defenceTeamWidth": 70,
      "defenceTeamWidthClass": "Wide"
    }
  ]
}
```

---

## players
```json
{
  "_id": 30981,
  "player_fifa_api_id": 158023,
  "player_name": "Lionel Messi",
  "birthday": "1987-06-24 00:00:00",
  "height": 170.18,
  "weight": 159,
  "attributes": [
    {
      "date": "2008-08-30 00:00:00",
      "overall_rating": 85,
      "potential": 94,
      "preferred_foot": "left",
      "crossing": 75,
      "finishing": 88,
      "heading_accuracy": 62,
      "short_passing": 83,
      "dribbling": 95,
      "ball_control": 95,
      "acceleration": 97,
      "sprint_speed": 90,
      "stamina": 73,
      "strength": 57,
      "vision": 83,
      "marking": 22,
      "standing_tackle": 27,
      "gk_diving": 6,
      "gk_handling": 11,
      "gk_reflexes": 8
    }
  ]
}
```

---

## matches
```json
{
  "_id": 492473,
  "season": "2008/2009",
  "stage": 1,
  "date": "2008-08-16 00:00:00",
  "league": {
    "league_id": 1,
    "name": "Belgium Jupiler League",
    "country": "Belgium"
  },
  "home_team": {
    "team_api_id": 9994,
    "goals": 1,
    "players": [39166, 94510, 183774]
  },
  "away_team": {
    "team_api_id": 9985,
    "goals": 1,
    "players": [28769, 31485, 39724]
  },
  "betting_odds": {
    "B365": {"H": 1.73, "D": 3.4,  "A": 5.0},
    "BW":   {"H": 1.75, "D": 3.3,  "A": 4.5}
  }
}
```
