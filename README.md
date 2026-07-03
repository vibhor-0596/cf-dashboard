# 🏆 Codeforces Performance Analyzer

An interactive web dashboard that transforms your Codeforces submission history into actionable performance insights — built with Python, Streamlit, and Plotly.

## 🚀 Features

- **Rating History** — Interactive line chart of your rating progression across all contests
- **Tag Analysis** — Bar chart of problems solved by topic to identify your strongest areas
- **Verdict Breakdown** — Donut chart showing AC vs WA vs TLE across all submissions
- **Difficulty Distribution** — See which problem ratings you solve most
- **Rating Predictor** — Weighted trend model that forecasts your rating over future contests
- **Problem Recommender** — Detects your 3 weakest tags and surfaces targeted practice problems at your rating level
- **Head-to-Head Comparison** — Compare two handles side by side with combined rating history and tag strength breakdown

## 🛠️ Tech Stack

- **Python** — Core language
- **Streamlit** — Web UI framework
- **Plotly** — Interactive visualizations
- **Pandas** — Data processing and transformation
- **Codeforces REST API** — Public API for contest, submission, and profile data

## ⚙️ How to Run

```bash
git clone https://github.com/vibhor-0596/cf-dashboard.git
cd cf-dashboard
pip3 install streamlit plotly pandas requests scikit-learn
streamlit run app.py
```

Then open `http://localhost:8501` in your browser and enter any Codeforces handle.

## 🔧 How It Works

The app fetches up to 10,000 submissions per user via the Codeforces public REST API (no authentication required). Raw JSON is processed with Pandas — grouping by verdict, extracting problem tags, deduplicating solved problems, and building dataframes for each visualization.

The **rating predictor** computes average rating change over your last 5 contests, dampens the trend over time, and caps it at ±50 per contest to stay realistic.

The **problem recommender** identifies your 3 least-solved tags and queries the CF problemset API filtered to your current rating range, returning 5 direct practice links per topic.

All API calls are cached with Streamlit's `@st.cache_data` for instant interactions after the first load.