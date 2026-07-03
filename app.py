import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="CF Dashboard", layout="wide")
st.title("🏆 Codeforces Performance Dashboard")

mode = st.radio("Mode", ["Single Handle", "Compare Two Handles"], horizontal=True)

@st.cache_data
def fetch_data(handle):
    rating = requests.get(f"https://codeforces.com/api/user.rating?handle={handle}").json()
    subs = requests.get(f"https://codeforces.com/api/user.status?handle={handle}&from=1&count=10000").json()
    info = requests.get(f"https://codeforces.com/api/user.info?handles={handle}").json()
    return rating, subs, info

def get_tags(submissions):
    tags = []
    for s in submissions:
        if s["verdict"] == "OK":
            for tag in s["problem"].get("tags", []):
                tags.append(tag)
    return pd.Series(tags).value_counts()

def get_rating_df(contests, label):
    return pd.DataFrame([{
        "Contest": c["contestName"],
        "Rating": c["newRating"],
        "Date": pd.to_datetime(c["ratingUpdateTimeSeconds"], unit="s"),
        "Handle": label
    } for c in contests])

if mode == "Single Handle":
    handle = st.text_input("Enter Codeforces Handle")
    if handle:
        with st.spinner("Fetching data..."):
            rating_resp, sub_resp, info_resp = fetch_data(handle)

        if rating_resp["status"] != "OK":
            st.error("Invalid handle.")
        else:
            contests = rating_resp["result"]
            submissions = sub_resp["result"]
            info = info_resp["result"][0]

            # Info card
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Current Rating", info.get("rating", "N/A"))
            c2.metric("Max Rating", info.get("maxRating", "N/A"))
            c3.metric("Rank", info.get("rank", "N/A").title())
            c4.metric("Contests", len(contests))

            # Rating history
            st.subheader("📈 Rating History")
            df_rating = get_rating_df(contests, handle)
            fig1 = px.line(df_rating, x="Date", y="Rating", hover_data=["Contest"], markers=True)
            st.plotly_chart(fig1, use_container_width=True)

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("🏷️ Problem Tags (Solved)")
                df_tags = get_tags(submissions).reset_index()
                df_tags.columns = ["Tag", "Count"]
                fig2 = px.bar(df_tags.head(15), x="Count", y="Tag", orientation="h", color="Count")
                fig2.update_layout(yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig2, use_container_width=True)

            with col2:
                st.subheader("✅ Verdict Breakdown")
                verdicts = [s["verdict"] for s in submissions if "verdict" in s]
                df_verdict = pd.Series(verdicts).value_counts().reset_index()
                df_verdict.columns = ["Verdict", "Count"]
                fig3 = px.pie(df_verdict, names="Verdict", values="Count", hole=0.4)
                st.plotly_chart(fig3, use_container_width=True)

            st.subheader("💪 Difficulty Distribution (Solved)")
            ratings, seen = [], set()
            for s in submissions:
                if s["verdict"] == "OK":
                    p = s["problem"]
                    key = (p.get("contestId"), p.get("index"))
                    if key not in seen and "rating" in p:
                        seen.add(key)
                        ratings.append(p["rating"])
            df_diff = pd.Series(ratings).value_counts().sort_index().reset_index()
            df_diff.columns = ["Difficulty", "Count"]
            fig4 = px.bar(df_diff, x="Difficulty", y="Count", color="Count")
            st.plotly_chart(fig4, use_container_width=True)

            st.subheader("🕐 Recent Submissions")
            recent = [{"Problem": s["problem"]["name"], "Verdict": s["verdict"],
                       "Language": s["programmingLanguage"],
                       "Time": pd.to_datetime(s["creationTimeSeconds"], unit="s")}
                      for s in submissions[:10]]
            st.dataframe(pd.DataFrame(recent), use_container_width=True)
            # Contest Performance Predictor
            # Contest Performance Predictor
            st.subheader("🔮 Rating Predictor")
            if len(contests) >= 3:
                df_pred = df_rating.copy().reset_index(drop=True)
                
                # Weighted moving average - recent contests matter more
                weights = list(range(1, len(df_pred) + 1))
                weighted_avg = sum(df_pred["Rating"].iloc[i] * weights[i] for i in range(len(df_pred))) / sum(weights)
                last_rating = df_pred["Rating"].iloc[-1]
                trend = df_pred["Rating"].diff().tail(5).mean()  # avg change over last 5 contests
                trend = max(min(trend, 50), -50)  # cap trend at ±50 per contest

                future_contests = st.slider("Predict after how many future contests?", 1, 20, 5)
                
                future_ratings = []
                current = last_rating
                for _ in range(future_contests):
                    current = current + trend * 0.7  # dampen trend over time
                    future_ratings.append(int(current))

                future_dates = pd.date_range(start=df_pred["Date"].iloc[-1], periods=future_contests + 1, freq="2W")[1:]
                df_future = pd.DataFrame({
                    "Date": future_dates,
                    "Rating": future_ratings,
                    "Type": "Predicted"
                })
                df_actual = df_pred[["Date", "Rating"]].copy()
                df_actual["Type"] = "Actual"

                df_plot = pd.concat([df_actual, df_future])
                fig_pred = px.line(df_plot, x="Date", y="Rating", color="Type",
                                   color_discrete_map={"Actual": "#636EFA", "Predicted": "#EF553B"},
                                   markers=True)
                st.plotly_chart(fig_pred, use_container_width=True)
                st.info(f"📈 Predicted rating after {future_contests} more contests: **{future_ratings[-1]}**")
            else:
                st.warning("Need at least 3 contests for prediction.")

                # Problem Recommender
            st.subheader("🎯 Personalized Practice Recommendations")
            
            # Find 3 weakest tags
            all_tags_series = get_tags(submissions)
            weak_tags = all_tags_series.tail(3).index.tolist()
            
            current_rating = info.get("rating", 1200)
            low, high = current_rating - 100, current_rating + 200

            st.markdown(f"**Your weakest topics:** {', '.join(weak_tags)}")
            st.markdown(f"**Showing problems rated {low}–{high}**")

            @st.cache_data
            def fetch_problems(tag):
                resp = requests.get(f"https://codeforces.com/api/problemset.problems?tags={tag}").json()
                return resp

            for tag in weak_tags:
                st.markdown(f"#### 🔖 {tag.title()}")
                resp = fetch_problems(tag)
                if resp["status"] == "OK":
                    problems = resp["result"]["problems"]
                    filtered = [p for p in problems if low <= p.get("rating", 0) <= high][:5]
                    if filtered:
                        for p in filtered:
                            cid, idx = p.get("contestId"), p.get("index")
                            url = f"https://codeforces.com/problemset/problem/{cid}/{idx}"
                            st.markdown(f"- [{p['name']}]({url}) — ⭐ {p.get('rating', '?')}")
                    else:
                        st.write("No problems found in this rating range.")

else:
    col1, col2 = st.columns(2)
    h1 = col1.text_input("Handle 1")
    h2 = col2.text_input("Handle 2")

    if h1 and h2:
        with st.spinner("Fetching data for both handles..."):
            r1, s1, i1 = fetch_data(h1)
            r2, s2, i2 = fetch_data(h2)

        if r1["status"] != "OK" or r2["status"] != "OK":
            st.error("One or both handles are invalid.")
        else:
            info1, info2 = i1["result"][0], i2["result"][0]

            # Side by side metrics
            st.subheader("📊 Head to Head")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric(f"{h1} Rating", info1.get("rating", "N/A"), delta=str(info1.get("rating", 0) - info2.get("rating", 0)))
            c2.metric(f"{h2} Rating", info2.get("rating", "N/A"))
            c3.metric(f"{h1} Max", info1.get("maxRating", "N/A"))
            c4.metric(f"{h2} Max", info2.get("maxRating", "N/A"))

            # Rating history on same chart
            st.subheader("📈 Rating History Comparison")
            df1 = get_rating_df(r1["result"], h1)
            df2 = get_rating_df(r2["result"], h2)
            df_combined = pd.concat([df1, df2])
            fig = px.line(df_combined, x="Date", y="Rating", color="Handle", markers=True, hover_data=["Contest"])
            st.plotly_chart(fig, use_container_width=True)

            # Tag comparison
            st.subheader("🏷️ Tag Strength Comparison")
            tags1 = get_tags(s1["result"])
            tags2 = get_tags(s2["result"])
            all_tags = set(tags1.index[:15]) | set(tags2.index[:15])
            df_tags_compare = pd.DataFrame({
                "Tag": list(all_tags),
                h1: [tags1.get(t, 0) for t in all_tags],
                h2: [tags2.get(t, 0) for t in all_tags]
            }).sort_values(h1, ascending=False)

            fig_tags = go.Figure()
            fig_tags.add_trace(go.Bar(name=h1, x=df_tags_compare["Tag"], y=df_tags_compare[h1]))
            fig_tags.add_trace(go.Bar(name=h2, x=df_tags_compare["Tag"], y=df_tags_compare[h2]))
            fig_tags.update_layout(barmode="group")
            st.plotly_chart(fig_tags, use_container_width=True)