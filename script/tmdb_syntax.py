import os
from pathlib import Path

from dotenv import load_dotenv

from tmdb_fetcher.src import TMDBFetcher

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

# Export Data
projENT.export_csv()