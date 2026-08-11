import itertools

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st


DATA_FILE = "nba_national_games_2025_26.csv"

NBA_TEAM_MAP = {
    "ATL": "Atlanta Hawks",
    "BOS": "Boston Celtics",
    "BKN": "Brooklyn Nets",
    "CHA": "Charlotte Hornets",
    "CHI": "Chicago Bulls",
    "CLE": "Cleveland Cavaliers",
    "DAL": "Dallas Mavericks",
    "DEN": "Denver Nuggets",
    "DET": "Detroit Pistons",
    "GSW": "Golden State Warriors",
    "HOU": "Houston Rockets",
    "IND": "Indiana Pacers",
    "LAC": "LA Clippers",
    "LAL": "Los Angeles Lakers",
    "MEM": "Memphis Grizzlies",
    "MIA": "Miami Heat",
    "MIL": "Milwaukee Bucks",
    "MIN": "Minnesota Timberwolves",
    "NOP": "New Orleans Pelicans",
    "NYK": "New York Knicks",
    "OKC": "Oklahoma City Thunder",
    "ORL": "Orlando Magic",
    "PHI": "Philadelphia 76ers",
    "PHX": "Phoenix Suns",
    "POR": "Portland Trail Blazers",
    "SAC": "Sacramento Kings",
    "SAS": "San Antonio Spurs",
    "TOR": "Toronto Raptors",
    "UTA": "Utah Jazz",
    "WAS": "Washington Wizards",
}

DEFAULT_EVENT_TYPES = [
    "Regular Season",
    "Emirates NBA Cup",
    "AWS NBA Rivals Week",
    "NBA Mexico City Game",
    "NBA Berlin Game",
    "NBA London Game",
    "NBA Finals",
]


st.set_page_config(page_title="NBA Streaming Guide", layout="wide")


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)
    df["game_type"] = df["gameLabel"].fillna("Regular Season")
    df["game_datetime"] = pd.to_datetime(df["gameDateTime"], errors="coerce")
    df["home_name"] = df["home"].map(NBA_TEAM_MAP)
    df["away_name"] = df["away"].map(NBA_TEAM_MAP)
    df["is_nba_matchup"] = df["home"].isin(NBA_TEAM_MAP) & df["away"].isin(NBA_TEAM_MAP)
    df["network_list"] = (
        df["national_broadcasters"]
        .fillna("")
        .str.split("/")
        .apply(lambda values: [item.strip() for item in values if item.strip()])
    )
    df["matchup"] = df["away_name"].fillna(df["away"]) + " @ " + df["home_name"].fillna(df["home"])
    return df


def get_team_games(df, selected_team, selected_event_types, nba_only):
    filtered = df[df["game_type"].isin(selected_event_types)].copy()
    if nba_only:
        filtered = filtered[filtered["is_nba_matchup"]]
    return filtered[
        (filtered["home_name"] == selected_team) | (filtered["away_name"] == selected_team)
    ].copy()


def get_network_counts(team_games):
    exploded = team_games.explode("network_list")
    exploded = exploded[exploded["network_list"].notna() & exploded["network_list"].ne("")]
    counts = exploded["network_list"].value_counts().reset_index()
    counts.columns = ["Network", "Broadcast Appearances"]
    total_appearances = counts["Broadcast Appearances"].sum()
    counts["Share"] = (counts["Broadcast Appearances"] / total_appearances * 100).round(1)
    return counts, exploded


def get_platform_coverage(team_games, networks):
    total_games = team_games["gameId"].nunique()
    rows = []

    for network in networks:
        covered_games = team_games[
            team_games["network_list"].apply(lambda values: network in values)
        ]["gameId"].nunique()
        rows.append(
            {
                "Platform Plan": network,
                "Covered Games": covered_games,
                "Coverage": covered_games / total_games if total_games else 0,
            }
        )

    for first, second in itertools.combinations(networks, 2):
        covered_games = team_games[
            team_games["network_list"].apply(
                lambda values: first in values or second in values
            )
        ]["gameId"].nunique()
        rows.append(
            {
                "Platform Plan": f"{first} + {second}",
                "Covered Games": covered_games,
                "Coverage": covered_games / total_games if total_games else 0,
            }
        )

    coverage = pd.DataFrame(rows)
    if coverage.empty:
        return coverage
    coverage["Coverage"] = (coverage["Coverage"] * 100).round(1)
    return coverage.sort_values(
        ["Covered Games", "Coverage", "Platform Plan"], ascending=[False, False, True]
    ).reset_index(drop=True)

df = load_data()

st.title("NBA National Broadcast Analytics")
st.caption("Find the best streaming platform mix for your NBA team.")

with st.sidebar:
    st.header("Filters")
    available_event_types = sorted(df["game_type"].unique())
    default_event_types = [
        event_type for event_type in DEFAULT_EVENT_TYPES if event_type in available_event_types
    ]
    selected_event_types = st.multiselect(
        "Game types",
        available_event_types,
        default=default_event_types,
    )
    nba_only = st.checkbox("Only include NBA vs NBA games", value=True)

available_teams = sorted(
    {
        team
        for team in pd.concat([df["home_name"], df["away_name"]]).dropna().unique()
    }
)

selected_team = st.selectbox(
    "Which team are you interested in?",
    available_teams,
    index=None,
    placeholder="Select a team...",
)

if not selected_team:
    st.info("Select a team to see its national broadcast profile.")
    st.stop()

if not selected_event_types:
    st.warning("Please choose at least one game type.")
    st.stop()

team_games = get_team_games(df, selected_team, selected_event_types, nba_only)

if team_games.empty:
    st.warning(f"No nationally broadcast games found for {selected_team} with these filters.")
    st.stop()

network_counts, exploded_team_games = get_network_counts(team_games)
coverage = get_platform_coverage(team_games, network_counts["Network"].tolist())

total_games = team_games["gameId"].nunique()
total_broadcast_appearances = len(exploded_team_games)
best_single = coverage[~coverage["Platform Plan"].str.contains(r" \+ ", regex=True)].head(1)
best_combo = coverage[coverage["Platform Plan"].str.contains(r" \+ ", regex=True)].head(1)

st.subheader(f"{selected_team} Broadcast Summary")

metric_cols = st.columns(4)
metric_cols[0].metric("National Games", total_games)
metric_cols[1].metric("Broadcast Appearances", total_broadcast_appearances)
metric_cols[2].metric(
    "Best Single Platform",
    best_single.iloc[0]["Platform Plan"] if not best_single.empty else "N/A",
    f"{best_single.iloc[0]['Coverage']}%" if not best_single.empty else None,
)
metric_cols[3].metric(
    "Best 2-Platform Combo",
    best_combo.iloc[0]["Platform Plan"] if not best_combo.empty else "N/A",
    f"{best_combo.iloc[0]['Coverage']}%" if not best_combo.empty else None,
)

st.caption("Broadcast appearances can be higher than games because one game may air on multiple platforms.")

left_col, right_col = st.columns([2, 1])

with left_col:
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(
        data=network_counts,
        x="Network",
        y="Broadcast Appearances",
        hue="Network",
        legend=False,
        palette="Set2",
        ax=ax,
    )
    for container in ax.containers:
        ax.bar_label(container)
    ax.set_title(f"{selected_team} National Broadcast Distribution")
    ax.set_xlabel("Network")
    ax.set_ylabel("Broadcast Appearances")
    ax.tick_params(axis="x", rotation=20)
    plt.tight_layout()
    st.pyplot(fig)

with right_col:
    st.write("Top Platform Coverage")
    st.dataframe(
        coverage.head(8),
        hide_index=True,
        column_config={
            "Coverage": st.column_config.ProgressColumn(
                "Coverage",
                format="%.1f%%",
                min_value=0,
                max_value=100,
            )
        },
        use_container_width=True,
    )

st.subheader("Broadcast Details")
detail_cols = [
    "game_datetime",
    "game_type",
    "matchup",
    "arenaName",
    "arenaCity",
    "national_broadcasters",
]
detail = team_games[detail_cols].sort_values("game_datetime").rename(
    columns={
        "game_datetime": "Date",
        "game_type": "Game Type",
        "matchup": "Matchup",
        "arenaName": "Arena",
        "arenaCity": "City",
        "national_broadcasters": "Networks",
    }
)
st.dataframe(detail, hide_index=True, use_container_width=True)

with st.expander("Network count table"):
    st.dataframe(network_counts, hide_index=True, use_container_width=True)
