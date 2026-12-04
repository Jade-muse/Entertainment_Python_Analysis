
import ast
from pathlib import Path
import pandas as pd


# 1. Define paths
REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data"
PROCESSED_DIR = RAW_DIR / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# 2. Helper function to parse production company IDs
def parse_company_ids(val):
    """
    Parse stringified lists or comma-separated production company IDs.
    """
    if isinstance(val, list):
        return val
    if pd.isna(val) or val == "":
        return []

    val_str = str(val).strip()

    if val_str.startswith("["):
        try:
            return ast.literal_eval(val_str)
        except (ValueError, SyntaxError):
            return []

    return [x.strip() for x in val_str.split(",") if x.strip()]


# 3. Merge the raw datasets
def merge_tmdb_data():
    ratings = pd.read_csv(RAW_DIR / "tmdb_ratings_raw.csv")
    future = pd.read_csv(RAW_DIR / "tmdb_future-ratings_raw.csv")
    details = pd.read_csv(RAW_DIR / "tmdb_details_raw.csv")
    genres = pd.read_csv(RAW_DIR / "tmdb_genres_raw.csv")
    companies_lookup = pd.read_csv(RAW_DIR / "tmdb_production-companies_raw.csv")

    # Combine historical and future ratings
    ratings = pd.concat([ratings, future], ignore_index=True)

    # Check for duplicate movie IDs
    for name, data in [
        ("ratings", ratings),
        ("details", details),
        ("genres", genres)
    ]:
        assert "movie_id" in data.columns, f"{name} is missing movie_id"
        assert not data["movie_id"].duplicated().any(), (
            f"Duplicate movie IDs found in {name}"
        )

    # Merge movie-level datasets
    df = (
        details
        .merge(genres, on="movie_id", how="left", validate="one_to_one")
        .merge(ratings, on="movie_id", how="left", validate="one_to_one")
    )

    # Verify that the merge didn't add or remove movie rows
    assert len(df) == len(details), "Unexpected change in row count after merge"
    
    # Map production company IDs to names and locations
    companies_lookup["company_id"] = (
        companies_lookup["company_id"].astype(str)
    )

    name_map = dict(zip(
        companies_lookup["company_id"],
        companies_lookup["name"]
    ))

    loc_map = dict(zip(
        companies_lookup["company_id"],
        companies_lookup["location"]
    ))

    parsed_ids = df["companies"].apply(parse_company_ids)

    df["company_names"] = parsed_ids.apply(
        lambda ids: ", ".join(
            name_map[str(i)]
            for i in ids
            if str(i) in name_map and pd.notna(name_map[str(i)])
        )
    )

    df["company_locations"] = parsed_ids.apply(
        lambda ids: ", ".join(
            str(loc_map[str(i)])
            for i in ids
            if str(i) in loc_map and pd.notna(loc_map[str(i)])
        )
    )

    return df


# 4. Clean the merged dataset
def clean_tmdb_data(df):
    df = df.copy()

    # Convert numeric columns
    numeric_cols = [
        "budget", "revenue", "est_profit",
        "runtime_mins", "pop_score", "vt_avg"
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Convert release dates
    if "release" in df.columns:
        df["release"] = pd.to_datetime(
            df["release"], errors="coerce"
        )

    # Replace unreported financial values (zeros) with missing values
    financial_cols = ["budget", "revenue"]
    df[financial_cols] = df[financial_cols].replace(0, float("nan"))
    # Recalculate estimated profit
    df["est_profit"] = df["revenue"] - 2*df["budget"]      # 2x budget is industry standard
    
    # rename/recalculate columns to be in terms of millions
    df = df.rename(columns={
        "budget": "budget_mil",
        "revenue": "revenue_mil",
        "est_profit": "est_profit_mil"
    })

    df[["budget_mil", "revenue_mil", "est_profit_mil"]] /= 1_000_000

    return df


# 5. Validate and summarize the cleaned dataset
def validate_tmdb_data(df):
    print("\n--- DATA VALIDATION ---")

    # Check movie IDs
    assert df["movie_id"].notna().all(), "Missing movie IDs found"
    assert not df["movie_id"].duplicated().any(), "Duplicate movies found"

    print(f"Total rows: {len(df):,}")
    print(f"Unique movies: {df['movie_id'].nunique():,}")

    # Check missing values
    print("\nMissing values (top 20 columns):")
    print(
        df.isna().sum()
        .sort_values(ascending=False)
        .head(20)
    )

    print("\nMissing value percentages:")
    print(
        (df.isna().mean() * 100)
        .round(1)
        .sort_values(ascending=False)
        .head(20)
    )

    # Check suspicious numeric values
    print("\nSuspicious values:")

    checks = {
        "Negative budgets": (df["budget_mil"] < 0).sum(),
        "Negative revenue": (df["revenue_mil"] < 0).sum(),
        "Negative runtime": (df["runtime_mins"] < 0).sum(),
        "Zero runtime": (df["runtime_mins"] == 0).sum(),
    }

    for label, count in checks.items():
        print(f"{label}: {count:,}")

    # Financial summaries (in millions)
    print("\nFinancial summaries (millions of dollars):")
    print(
        df[["budget_mil", "revenue_mil", "est_profit_mil"]]
        .describe()
        .round(2)
    )

    # Categorical variables
    for col in ["status", "language"]:
        if col in df.columns:
            print(f"\n{col} values:")
            print(df[col].value_counts(dropna=False).head(20))

    # Merge checks
    print("\nMerge checks:")

    for col in ["genres", "vt_avg", "company_names"]:
        if col in df.columns:
            print(f"Missing {col}: {df[col].isna().sum():,}")


# 6. Create a separate profitability dataset
def create_profitability_data(df):
    """
    Keeps released, English-language movies with at least one
    production company located in the United States, complete
    financial information, and available genre information.
    """
    profit_df = df[
        (df["status"] == "Released")
        & (df["language"] == "en")
        & df["company_locations"].str.contains(
            "United States", case=False, na=False
        )
        & df["budget_mil"].notna()
        & df["revenue_mil"].notna()
        & df["est_profit_mil"].notna()
        & df["genres"].notna()
    ].copy()

    return profit_df


# 7. Run the complete pipeline
def main():
    # Merge raw datasets
    df = merge_tmdb_data()

    # Save merged dataset before cleaning
    merged_path = PROCESSED_DIR / "tmdb_merged.csv"
    df.to_csv(merged_path, index=False)

    # Clean dataset
    df = clean_tmdb_data(df)

    # Validate cleaned dataset
    validate_tmdb_data(df)

    # Save cleaned dataset
    output_path = PROCESSED_DIR / "tmdb_cleaned.csv"
    df.to_csv(output_path, index=False)

    # Create and save profitability subset
    profit_df = create_profitability_data(df)

    profit_path = PROCESSED_DIR / "tmdb_profitability.csv"
    profit_df.to_csv(profit_path, index=False)

    print(f"\nProfitability dataset: {len(profit_df):,} movies")
    print(f"Saved profitability dataset: {profit_path}")


if __name__ == "__main__":
    main()
