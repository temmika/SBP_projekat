# V2 - Optimizovana logička šema

V2 šema nastaje transformacijom V1 šeme primjenom sljedećih tehnika:
- **Computed pattern** — preračunata polja `total_goals`, `win_result`, `rating_growth`, `latest_attrs`, `birth_year`
- **Extended reference pattern** — stil igre tima denormalizovan direktno u `matches`
- **Indeksiranje** — indeksi na često korištenim poljima za filtriranje i grupiranje

Kolekcije `leagues` i `teams` ostaju nepromijenjene.

---

## players (prošireno)
Dodata preračunata polja na nivou dokumenta — eliminišu potrebu za `$unwind` nad nizom `attributes` (183k zapisa).

```json
{
  "_id": 30981,
  "player_fifa_api_id": 158023,
  "player_name": "Lionel Messi",
  "birthday": "1987-06-24 00:00:00",
  "height": 170.18,
  "weight": 159,
  "birth_year": 1987,
  "first_overall_rating": 85,
  "last_overall_rating": 94,
  "rating_growth": 9,
  "latest_attrs": {
    "overall_rating": 94,
    "potential": 94,
    "preferred_foot": "left",
    "dribbling": 96,
    "finishing": 93,
    "vision": 90,
    "short_passing": 88,
    "ball_control": 96,
    "sprint_speed": 90,
    "stamina": 75,
    "date": "2015-12-17 00:00:00"
  },
  "attributes": ["..."]
}
```

---

## matches (prošireno)
Dodata preračunata polja i denormalizovan stil igre tima — eliminišu `$lookup` i `$expr` komparacije.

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
    "players": [39166, 94510, 183774],
    "play_style": {
      "buildUpPlaySpeedClass": "Balanced",
      "buildUpPlayPassingClass": "Mixed",
      "defencePressureClass": "Medium",
      "defenceAggressionClass": "Press"
    }
  },
  "away_team": {
    "team_api_id": 9985,
    "goals": 1,
    "players": [28769, 31485, 39724],
    "play_style": {
      "buildUpPlaySpeedClass": "Fast",
      "buildUpPlayPassingClass": "Mixed",
      "defencePressureClass": "High",
      "defenceAggressionClass": "Press"
    }
  },
  "total_goals": 2,
  "win_result": "draw",
  "betting_odds": {
    "B365": {"H": 1.73, "D": 3.4, "A": 5.0},
    "BW":   {"H": 1.75, "D": 3.3, "A": 4.5}
  }
}
```

---

## Indeksi

### matches
| Polje | Svrha |
|-------|-------|
| `home_team.team_api_id` | Filtriranje po domaćem timu |
| `away_team.team_api_id` | Filtriranje po gostujućem timu |
| `home_team.team_api_id + season` | Grupiranje po timu i sezoni |
| `away_team.team_api_id + season` | Grupiranje po timu i sezoni |
| `win_result + home_team.team_api_id` | Brzo filtriranje pobjednika |
| `win_result + away_team.team_api_id` | Brzo filtriranje pobjednika |
| `league.name + season` | Grupiranje po ligi i sezoni |
| `home_team.play_style.buildUpPlaySpeedClass` | Filtriranje po stilu igre |

### players
| Polje | Svrha |
|-------|-------|
| `latest_attrs.potential` | Sortiranje po potencijalu |
| `latest_attrs.overall_rating` | Sortiranje po rejtingu |
| `birth_year` | Filtriranje po godini rođenja |
| `rating_growth` | Sortiranje po napretku |
| `birth_year + latest_attrs.potential` | Mladi igrači sa visokim potencijalom |
| `birth_year + overall + potential` | Potcenjeni mladi igrači |
