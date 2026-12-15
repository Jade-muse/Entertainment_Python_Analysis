import os
from pathlib import Path

from dotenv import load_dotenv
from py_ent_jadedev import TMDBFetcher

# Package Link: https://pypi.org/project/py-ent-jadedev/0.1.1/

# Tutorial: 
## define your parameters, API token, and  for the past and future calls in your own .py
## Initialize a class object with the API token
## Use build_range/paramters/url to set up needed specifications
## Repeat as necesssary
## Use fetch_data to pull in raw files, clean, and load into pandas dataframes
## Use export_csv to save off all data into csv files
    # (optional all bool to include other raw datasets)

# Personal Script
## Set GitHub to update every six months
## Write analysis on website specifying parameters used at time of analysis,
    # Rather than hardcoded into the app or EDA section


# Load Token from environment (either GitHub or .env)
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=env_path)

tmdb_token = os.environ["TMDB_TOKEN"]

# Set filters
past_filters = {
    "language": "en-US",
    "region": "US",
    "vote_count.gte": 100,
    "with_runtime.gte": 41,
    "with_release_type": "2|3",
    "sort_by": "title.asc"
}

future_filters = {
    "language": "en-US",
    "region": "US",
    "with_release_type": "2|3",
    "sort_by": "release_date.asc",
    "without_genres": 10770
}

# Initialize Class Object
projENT = TMDBFetcher(tmdb_token)

# Pull past 20 years of movies given filters
projENT.build_range('past', 20)
projENT.build_parameters(past_filters)
projENT.build_url('discover', 'movie')
projENT.fetch_data()

# Pull future 10 years of movies given filters
projENT.build_range('future', 10)
projENT.build_parameters(future_filters)
projENT.build_url('discover', 'movie')
projENT.fetch_data()

# Optional Cleaning (vetoed)
# genre_cols = pd.DataFrame(projENT.df_complete["genres"].tolist(), index=projENT.df_complete.index).reindex(columns=[0, 1, 2, 3])
# projENT.df_complete[["main_genre", "sub_genre", "secondary_genre", "minor_genre"]] = genre_cols
# projENT.df_complete.drop(columns=["genres"], inplace=True, errors= "ignore")

# Export Data
projENT.export_csv()