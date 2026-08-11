#%%
import json

with open("scheduleLeagueV2.json", "r", encoding="utf-8") as f:
    data = json.load(f)

games = [
    g
    for d in data["leagueSchedule"]["gameDates"]
    for g in d["games"]
]

print("total games:", len(games))
# %%
import pandas as pd

# 1) flatten all games
games = [
    g
    for d in data["leagueSchedule"]["gameDates"]
    for g in d.get("games", [])
]

# 2) select only national broadcaster
def get_national_list(g):
    b = g.get("broadcasters", {}) or {}

    def pack(lst, kind):
        out = []
        for x in (lst or []):
            out.append({
                "kind": kind,  # tv / radio / ott
                "display": x.get("broadcasterDisplay"),
                "abbr": x.get("broadcasterAbbreviation"),
                "scope": x.get("broadcasterScope"),
                "media": x.get("broadcasterMedia"),
                "id": x.get("broadcasterId"),
                "desc": x.get("broadcasterDescription"),
            })
        return out

    natl = []
    natl += pack(b.get("nationalBroadcasters"), "tv")
    natl += pack(b.get("nationalOttBroadcasters"), "ott")
    return natl
#%%
rows = []
season = data["leagueSchedule"].get("seasonYear")

for g in games:
    home = g.get("homeTeam", {}) or {}
    away = g.get("awayTeam", {}) or {}

    natl_list = get_national_list(g)
    natl_names = sorted({x["display"] for x in natl_list if x.get("display")})
    natl_str = " / ".join(natl_names)

    rows.append({
        "gameId": g.get("gameId"),
        "gameDate": g.get("gameDateEst"),
        "gameDateTime": g.get("gameDateTimeEst"),
        "season": season,
        "gameLabel": g.get("gameLabel"),
        "gameSubLabel": g.get("gameSubLabel"),
        "arenaName": g.get("arenaName"),
        "arenaCity": g.get("arenaCity"),
        "home": home.get("teamTricode"),
        "away": away.get("teamTricode"),
        "national_broadcasters": natl_str,
        "national_detail": natl_list,  
    })

df = pd.DataFrame(rows)
#%%
# 3) keep only National broadcaster game
df_natl = df[df["national_broadcasters"].ne("")].reset_index(drop=True)

print("all games:", len(df))
print("national games:", len(df_natl))
df_natl.head()

# %%
df_natl.to_csv("nba_national_games_2025_26_2.csv", index=False)
# %%
