import pandas as pd
import plotly.express as px
import streamlit as st

## AI Starter Pack ##

# helps users explore your question and findings
# has meaningful interaction
# Connect the interaction to the analysis or report

st.set_page_config(page_title="TMDB Movie Profitability EDA", layout="wide")

@st.cache_data
def load_data():
    df = pd.read_csv("data/tmdb_profitability.csv")
    df["release"] = pd.to_datetime(df["release"], errors="coerce")
    df["release_year"] = df["release"].dt.year
    return df.dropna(subset=["release_year", "prime_genre", "budget_mil", "revenue_mil", "est_profit_mil"])

df = load_data()

st.title("TMDB Movie Financial & Genre Analysis")
st.markdown("Explore how production budget, runtime, and genre relate to box office revenue and estimated profit.")

# --- SIDEBAR FILTERS ---
st.sidebar.header("Filter Movies")

# 1. Genre selector (multiselect or slider-style select_slider)
genres = sorted(df["genres"].unique())
selected_genres = st.sidebar.multiselect("Primary Genre", options=genres, default=genres[:5])

# 2. Year slider
min_yr, max_yr = int(df["release_year"].min()), int(df["release_year"].max())
yr_range = st.sidebar.slider("Release Year", min_value=min_yr, max_value=max_yr, value=(min_yr, max_yr))

# 3. Budget slider ($ Millions)
min_bud, max_bud = float(df["budget_mil"].min()), float(df["budget_mil"].max())
bud_range = st.sidebar.slider("Budget ($ Millions)", min_value=min_bud, max_value=max_bud, value=(min_bud, max_bud))

# 4. Profit slider ($ Millions)
min_prof, max_prof = float(df["est_profit_mil"].min()), float(df["est_profit_mil"].max())
prof_range = st.sidebar.slider("Estimated Profit ($ Millions)", min_value=min_prof, max_value=max_prof, value=(min_prof, max_prof))

# Apply filters
filtered_df = df[
    (df["genres"].isin(selected_genres))
    & (df["release_year"].between(yr_range[0], yr_range[1]))
    & (df["budget_mil"].between(bud_range[0], bud_range[1]))
    & (df["est_profit_mil"].between(prof_range[0], prof_range[1]))
]

# --- SUMMARY METRICS (EDA) ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Filtered Movies", f"{len(filtered_df):,}")
col2.metric("Median Budget", f"${filtered_df['budget_mil'].median():.1f}M" if not filtered_df.empty else "N/A")
col3.metric("Median Revenue", f"${filtered_df['revenue_mil'].median():.1f}M" if not filtered_df.empty else "N/A")
col4.metric("Median Est. Profit", f"${filtered_df['est_profit_mil'].median():.1f}M" if not filtered_df.empty else "N/A")

if filtered_df.empty:
    st.warning("No movies match your current filter settings. Try widening your sliders.")
    st.stop()

# --- VISUALIZATIONS ---
tab1, tab2, tab3 = st.tabs(["Regression Analysis", "Correlation Matrix", "EDA by Genre"])

with tab1:
    st.subheader("Budget vs. Revenue (with OLS Regression Trendline)")
    fig_reg = px.scatter(
        filtered_df,
        x="budget_mil",
        y="revenue_mil",
        color="prime_genre",
        trendline="ols",
        hover_data=["title", "release_year", "est_profit_mil"],
        labels={
            "budget_mil": "Budget ($ Millions)",
            "revenue_mil": "Revenue ($ Millions)",
            "genre": "Primary Genre"
        }
    )
    st.plotly_chart(fig_reg, use_container_width=True)

with tab2:
    st.subheader("Correlation Heatmap of Numeric Features")
    num_cols = ["budget_mil", "revenue_mil", "est_profit_mil", "runtime_mins", "pop_score", "vt_avg"]
    available_cols = [c for c in num_cols if c in filtered_df.columns]
    corr_matrix = filtered_df[available_cols].corr().round(2)
    
    fig_corr = px.imshow(
        corr_matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1
    )
    st.plotly_chart(fig_corr, use_container_width=True)

with tab3:
    st.subheader("Profit Distribution by Primary Genre")
    fig_box = px.box(
        filtered_df,
        x="prime_genre",
        y="est_profit_mil",
        color="prime_genre",
        labels={"prime_genre": "Primary Genre", "est_profit_mil": "Estimated Profit ($ Millions)"}
    )
    st.plotly_chart(fig_box, use_container_width=True)
