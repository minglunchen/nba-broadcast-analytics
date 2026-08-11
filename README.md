# NBA Broadcast Analytics

A Streamlit dashboard for exploring the 2025–26 NBA national broadcast schedule and comparing streaming-platform coverage for any team.

## Features

- Filter nationally televised games by team and event type.
- Compare individual networks and two-platform combinations.
- Review coverage percentages, upcoming games, and broadcast trends.
- Focus the analysis on NBA-versus-NBA matchups.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The repository includes the schedule dataset used by the dashboard. `broacasting.py` contains the data-preparation workflow used to generate it.

## Tech stack

Python, pandas, Streamlit, Matplotlib, Seaborn, and NBA API.

## Data note

Broadcast schedules can change during the season. Results reflect the included dataset and should be refreshed before making subscription decisions.
