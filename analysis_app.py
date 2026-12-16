import pandas as pd
import plotly.express as px
import streamlit as st
import ast

st.set_page_config(
    page_title="TMDB Movie Analysis",
    layout="wide"
)

@st.cache_data
def load_data():
    df = pd.read_csv("data/tmdb_profitability.csv")

    df["release"] = pd.to_datetime(df["release"], errors="coerce")
    df["release_year"] = df["release"].dt.year

    # Convert genre strings into lists
    df["genres"] = df["genres"].apply(ast.literal_eval)

    return df.dropna(
        subset=[
            "release_year",
            "budget_mil",
            "revenue_mil",
            "est_profit_mil"
        ]
    )

df = load_data()

st.title("TMDB Movie Financial & Genre Analysis")
st.write(
    "Explore how movie budgets, genres, release years, "
    "and audience ratings relate to estimated profitability."
)

st.sidebar.header("Filter Movies")

# Release year
min_year = int(df["release_year"].min())
max_year = int(df["release_year"].max())

year_range = st.sidebar.slider(
    "Release Year",
    min_year,
    max_year,
    (min_year, max_year)
)

# Genre
all_genres = sorted({
    genre
    for genres in df["genres"]
    for genre in genres
})

selected_genres = st.sidebar.multiselect(
    "Genres",
    options=all_genres,
    default=all_genres
)

# Apply filters
filtered_df = df[
    df["release_year"].between(*year_range)
    & df["genres"].apply(
        lambda genres: any(g in selected_genres for g in genres)
    )
]

if filtered_df.empty:
    st.warning("No movies match your filters.")
    st.stop()

tab1, tab2, tab3 = st.tabs([
    "Overview",
    "Genre Analysis",
    "Movie Characteristics"
])

with tab1:
    st.subheader("Overall Movie Profitability")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Movies", f"{len(filtered_df):,}")
    col2.metric("Median Budget",
                f"${filtered_df['budget_mil'].median():.1f}M")
    col3.metric("Median Revenue",
                f"${filtered_df['revenue_mil'].median():.1f}M")
    col4.metric("Median Est. Profit",
                f"${filtered_df['est_profit_mil'].median():.1f}M")

    # Profit distribution
    fig = px.histogram(
        filtered_df,
        x="est_profit_mil",
        nbins=50,
        title="Distribution of Estimated Movie Profit",
        labels={"est_profit_mil": "Estimated Profit ($ Millions)"}
    )

    fig.add_vline(
        x=0,
        line_dash="dash",
        line_color="red",
        annotation_text="Break-even"
    )

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    # Profitability breakdown
    profitability = pd.DataFrame({
        "Category": ["Profitable", "Unprofitable", "Break-even"],
        "Count": [
            (filtered_df["est_profit_mil"] > 0).sum(),
            (filtered_df["est_profit_mil"] < 0).sum(),
            (filtered_df["est_profit_mil"] == 0).sum()
        ]
    })

    fig = px.bar(
        profitability,
        x="Category",
        y="Count",
        title="Movies by Profitability"
    )

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

with tab2:
    st.subheader("Profitability by Genre")

    genre_df = filtered_df.explode("genres")

    genre_summary = (
        genre_df.groupby("genres")
        .agg(
            movie_count=("movie_id", "count"),
            median_profit=("est_profit_mil", "median"),
            median_budget=("budget_mil", "median"),
            profitable_count=("est_profit_mil", lambda x: (x > 0).sum())
        )
        .reset_index()
    )

    genre_summary["percent_profitable"] = (
        genre_summary["profitable_count"]
        / genre_summary["movie_count"] * 100
    )

    # Median profit
    fig = px.bar(
        genre_summary.sort_values("median_profit"),
        x="median_profit",
        y="genres",
        orientation="h",
        title="Median Estimated Profit by Genre",
        labels={
            "median_profit": "Median Estimated Profit ($ Millions)",
            "genres": "Genre"
        }
    )

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    # Percentage profitable
    fig = px.bar(
        genre_summary.sort_values("percent_profitable"),
        x="percent_profitable",
        y="genres",
        orientation="h",
        title="Percentage of Profitable Movies by Genre",
        labels={
            "percent_profitable": "Profitable Movies (%)",
            "genres": "Genre"
        }
    )

    fig.update_xaxes(range=[0, 100])

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    # Median budget
    fig = px.bar(
        genre_summary.sort_values("median_budget"),
        x="median_budget",
        y="genres",
        orientation="h",
        title="Median Budget by Genre",
        labels={
            "median_budget": "Median Budget ($ Millions)",
            "genres": "Genre"
        }
    )

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    st.caption(
        "Movies can belong to multiple genres, so a movie may "
        "contribute to more than one genre's statistics."
    )

with tab3:
    st.subheader("Budget and Estimated Profit")

    # Budget vs. profit
    budget_corr = filtered_df["budget_mil"].corr(
        filtered_df["est_profit_mil"]
    )

    fig = px.scatter(
        filtered_df,
        x="budget_mil",
        y="est_profit_mil",
        hover_data=["title", "release_year"],
        title=f"Budget vs. Estimated Profit (Correlation: {budget_corr:.3f})",
        labels={
            "budget_mil": "Budget ($ Millions)",
            "est_profit_mil": "Estimated Profit ($ Millions)"
        },
        opacity=0.6
    )

    fig.add_hline(y=0, line_dash="dash", line_color="red")

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    # Profit over time
    st.subheader("Profitability Over Time")

    yearly_profit = (
        filtered_df.groupby("release_year")
        .agg(
            median_profit=("est_profit_mil", "median"),
            movie_count=("movie_id", "count")
        )
        .reset_index()
    )

    fig = px.line(
        yearly_profit,
        x="release_year",
        y="median_profit",
        hover_data=["movie_count"],
        markers=True,
        title="Median Estimated Profit by Release Year",
        labels={
            "release_year": "Release Year",
            "median_profit": "Median Estimated Profit ($ Millions)"
        }
    )

    fig.add_hline(y=0, line_dash="dash", line_color="red")

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")

    # Audience ratings vs. profit
    rating_data = filtered_df.dropna(subset=["vt_avg", "est_profit_mil"])

    rating_corr = rating_data["vt_avg"].corr(
        rating_data["est_profit_mil"]
    )

    fig = px.scatter(
        rating_data,
        x="vt_avg",
        y="est_profit_mil",
        hover_data=["title", "release_year"],
        title=f"Audience Rating vs. Estimated Profit (Correlation: {rating_corr:.3f})",
        labels={
            "vt_avg": "Average Audience Rating",
            "est_profit_mil": "Estimated Profit ($ Millions)"
        },
        opacity=0.5
    )

    fig.add_hline(y=0, line_dash="dash", line_color="red")

    st.plotly_chart(fig, use_container_width=True)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")