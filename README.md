# 🌿 Carbon Registry Quality Dashboard

An interactive data quality and trend analysis dashboard for voluntary carbon offset projects, built to mirror the kind of due-diligence analysis Sylvera performs on carbon credits.

## What It Does

- **Market Overview** — project and credit distribution by scope, registry, country, and retirement ratio
- **Data Quality Scoring** — scores each of 11,110 projects across 8 key analyst fields (methodology, vintage, developer, site location, estimated reductions etc.), generating a completeness grade (High / Medium / Low)
- **Risk Flags** — automatically surfaces four risk patterns: high issuance with near-zero retirement, uncovered reversals, canceled projects with credits outstanding, and listed projects with no credits issued
- **Project Explorer** — searchable, filterable table of all projects with completeness and flag data; exportable to CSV

## Data Source

[Berkeley Carbon Trading Project — Voluntary Registry Offsets Database (v2026-02)](https://gspp.berkeley.edu/berkeley-carbon-trading-project/offsets-database)

Covers 11,110+ projects across ACR, ART, CAR, Gold Standard, and Verra registries.

Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Tech Stack

- Python / Pandas — data pipeline and completeness scoring
- Streamlit — dashboard framework
- Plotly — interactive charts

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Download data
# Place Voluntary-Registry-Offsets-Database--v2026-02.xlsx in /mnt/user-data/uploads/
# (or update the path in app.py)

# Run
streamlit run app.py
```

## Why I Built This

This project demonstrates the kind of data quality assessment work that underpins carbon credit rating — identifying gaps in project documentation, flagging suspicious issuance/retirement patterns, and surfacing risk signals across registries. It uses publicly available data to replicate the analytical lens of organisations like Sylvera.

Built by [Tijo Vinu](https://www.linkedin.com/in/tijo-v-vinu) · MSc Data Science (Distinction), Kingston University London
