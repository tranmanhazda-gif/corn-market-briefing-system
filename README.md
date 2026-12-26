# 🌽 Corn Market Briefing System (CMBS)

A Python and Streamlit dashboard built around one question: if I were a junior grain merchandiser arriving at 8:00 AM, how could I understand today's corn market in under five minutes?

![Dashboard Overview](screenshots/dashboard_overview.png)

## What it does

* **Live price:** CBOT corn futures from Yahoo Finance, shown in dollars per bushel
* **Trend:** 20, 50 and 100 day moving averages, volume and price charts
* **WASDE Tracker:** U.S. corn balance sheet pulled from USDA's monthly data files, with ending stocks, production and demand charts
* **Calendar spreads:** compares contract months and reads the market as carry or inverted
* **Market journal:** my daily read of the market, searchable by keyword

## Why I built it

I study Agricultural Business and Management at NC State University and I want to work in commodity trading or grain merchandising. This project follows the daily routine of that job.

Claude AI helped me write the code. The journal entries and market calls are my own.

## How to run it

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python src/data_download.py
python src/clean_data.py
python src/indicators.py
python src/visualize.py
python -m streamlit run dashboard/app.py
```

To add WASDE reports, list the months you want:

```
python src/wasde_backfill.py 2026-10 2026-11 2026-12
```

## Known limitations

* Price history uses Yahoo's continuous contract (ZC=F), so switching contract months can show up as a price jump
* Price history and charts update only when the scripts are run again
* Yahoo Finance may not return every deferred contract, so the spreads page allows manual entry

## Next steps

* Score my market calls against the matching futures contract
* Put the dashboard online
* Add soybeans and wheat
