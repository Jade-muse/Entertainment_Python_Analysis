import os
import time
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = "https://api.themoviedb.org/3"
POSTER = "https://image.tmdb.org/t/p/w500"

### TO RUN:
### uv run --env-file .env script/tmdb_api_access.py

# Additionally, TMBD requires attribution for their data. 
## This will mean extra effort to make sure any data or vis attributes them
## correctly or we may face legal action.

# TMBD has a 6 month limit of cached data. This means that 6 months
## after obtaining the data we must either delete it or refresh our requests.
## Another term makes it appear that also applies to our analyses. 
## GitHub Actions will be used to automate this retrieval

# Lastly, we must use the TMDB logo to identify our use of TMDB, the TMDB APIs, 
## or TMDB Content. So a logo needs to be downloaded and placed alongside vis we produce


def get_json(url, headers, parameters= None):
    '''
    A safeguard provided by Gemini AI
    '''
    for _ in range(3):
        try:
            r = requests.get(url, headers=headers, params=parameters, timeout=15)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1)
    return {}



def fetch_baseline(head, base_url, filters:dict, tot_pg:int, idb:dict, mdb: dict):
    for i in range(1, tot_pg + 1):
        params = {**filters, "page": i}
        response = get_json(base_url, head, parameters= params)
        found = response.get("results", [])
        for entry in found:
            movID = entry["id"]

            if not movID in idb:
                idb.add(movID)

                poster = f"{POSTER}{entry['poster_path']}" if entry["poster_path"] else None
                name = entry["title"]
                lang = entry["original_language"]
                rel_date = entry["release_date"]
                pop = entry["popularity"]
                score = entry["vote_average"]

                mdb[movID] = {
                "title": name,
                "language": lang,
                "release": rel_date,
                "poster_url": poster,
                "pop_score": pop,
                "vt_avg": score
                }
        
        time.sleep(0.035)


def tmdb_request_byyr(head, src: Literal["discover", "search"], endpt: Literal["movie", "tv", "person", "company", "multi"], yrs:list[int], idb:set, mdb:dict, filters:dict):
    """
    Fetches data from TMDB for a given set of years and endpoint query. 
    For a movie request, see fetch_movie

    ⚠️ WARNING: `page` and `release_date` are hardcoded inside this function.
    Passing them in `**filters` will overwrite the defaults.

    Args:
        head: Valid authentication headers for the request
        src: The TMDB query type (e.g., 'discover' or 'search')
        endpt: The relevant TMDB endpoint (e.g., 'movie' or 'person')
        yrs: A list of all years to loop through
        idb: An empty dictionary to store movie IDS
        mdb: And empty dictionary to store baseline movie details
        filters: Any desired TMDB parameters to add into the request
    """

    year = yrs.pop()
    if src == "discover":
        if not endpt == "movie" and not endpt == "tv":
            raise ValueError("Incorrect endpoint. Discover only uses 'movie' or 'tv'.")
        base_url = f"{ROOT}/discover/{endpt}"
    elif src == "search":
        if "query" not in filters:
            raise ValueError("Missing 'query' term in filters.")
        base_url = f"{ROOT}/search/{endpt}"
    else:
        raise ValueError(f"Invalid option '{src}'. Must be either 'search' or 'discover'.")

    set_params = {
        "page": 1, 
        "release_date.gte": f"{year}-01-01", 
        "release_date.lte": f"{year}-12-31"
    }
    set_params.update(filters)

    yrdata = get_json(base_url, head, parameters= set_params)
    tot_pg = yrdata.get("total_pages", 0)
    print(f"Fetching {year}: {tot_pg} pages...")

    fetch_baseline(head, base_url, set_params, tot_pg, idb, mdb)
    
    if not yrs:
        return
    
    tmdb_request_byyr(head= head, src= src, endpt= endpt, yrs=yrs, idb= idb, mdb=mdb, filters= filters)



def fetch_movie(head, ids:set[int], details:dict, genres:dict, companies:dict):
    print("Fetching movie details:")
    total = len(ids)

    for idx, i in enumerate(ids, start=1):
        if idx % 100 == 0 or idx == total:
            print(f"Progress: {idx / total:.0%}")

        url = f"{ROOT}/movie/{i}"
        curr = get_json(url, head)
        if not curr:
            continue

        # db1: id, status, runtime, budg, rev, gain(est_profit), comp_ids
        id = curr["id"]
        s = curr["status"]
        run = curr["runtime"]
        bud = curr["budget"]
        rev = curr["revenue"]
        gain = (rev - (2*bud)) / 1000000
        production = [c["id"] for c in curr.get("production_companies", [])]

        details[id] = {
            "status": s,
            "runtime_mins": run,
            "budget": bud,
            "revenue": rev,
            "est_profit": gain,
            "companies": production
        }

        # db2: id, genres[name]
        gen = [g["name"] for g in curr.get("genres", [])]

        genres[id] = {
            "genres": gen
        }

        # db3: comp_id, comp_name, comp_origin
        country_lookup = {
            pc["iso_3166_1"]: pc["name"]
            for pc in curr.get("production_countries", [])
        }
        '''
        This list comprehension creates a temporary, updating dictionary
        to find the necessary expansions of country codes, which will then be used
        to translate found codes in the companies dictionary
        '''

        companies.update({
            c["id"]: {
                "name": c["name"],
                "location": (
                    country_lookup.get(c["origin_country"], c["origin_country"])
                    if len(country_lookup.get(c["origin_country"], c["origin_country"])) >= len(companies.get(c["id"], {}).get("location", ""))
                    else companies[c["id"]]["location"]
                )
            }
            for c in curr.get("production_companies", [])
        })
        '''
        Using a more complex list comprehension, the provided companies dictionary
        is updated to include the ID, name, and location of each production company.
        This dictionary will later be used as a join to the details dictionary
        '''
        
        time.sleep(0.035)
    print("Complete")



def tmdb_request_future(head, src: Literal["discover", "search"], endpt: Literal["movie", "tv", "person", "company", "multi"], strt_date:str, span:int, iddata:set, pastmovids:set, movdata:dict, filters:dict):
    print("Fetching future movie details:")
    fyr = date.fromisoformat(strt_date).year + span

    if src == "discover":
        if not endpt == "movie" and not endpt == "tv":
            raise ValueError("Incorrect endpoint. Discover only uses 'movie' or 'tv'.")
        base_url = f"{ROOT}/discover/{endpt}"
    elif src == "search":
        if "query" not in filters:
            raise ValueError("Missing 'query' term in filters.")
        base_url = f"{ROOT}/search/{endpt}"
    else:
        raise ValueError(f"Invalid option '{src}'. Must be either 'search' or 'discover'.")

    set_params = {
        "page": 1, 
        "release_date.gte": f"{strt_date}", 
        "release_date.lte": f"{fyr}-12-31"
    }
    set_params.update(filters)

    fdata = get_json(base_url, head, set_params)
    tot_pg = fdata.get("total_pages", 0)

    for i in range(1, tot_pg + 1):
        params = {**set_params, "page": i}
        response = get_json(base_url, head, params)
        found = response.get("results", [])
        for entry in found:
            movID = entry["id"]

            if (not movID in iddata) and (not movID in pastmovids):
                iddata.add(movID)

                poster = f"{POSTER}{entry['poster_path']}" if entry["poster_path"] else None
                name = entry["title"]
                lang = entry["original_language"]
                rel_date = entry["release_date"]
                pop = entry["popularity"]

                movdata[movID] = {
                    "title": name,
                    "language": lang,
                    "release": rel_date,
                    "poster_url": poster,
                    "pop_score": pop,
                }
                
        time.sleep(0.035)
    print("Complete")



### TEMPORARY CODE. ARTIFACT FROM PREVIOUS RUN
def cycle_request(yrs:list[int], idb:set, mdb:dict, head):
    poster_root = "https://image.tmdb.org/t/p/w500" # will need a separate request without auth key to find and store actual jpg.
    year = yrs.pop()

    url = f"https://api.themoviedb.org/3/discover/movie?include_adult=false&include_video=false&language=en-US&page=1&release_date.gte={year}-01-01&release_date.lte={year}-12-31&region=US&sort_by=title.asc&vote_count.gte=100&with_release_type=2%7C3&with_runtime.gte=41"
    yrdata = get_json(url, head)
    tot_pg = yrdata.get("total_pages", 0)
    print(f"Fetching {year}: {tot_pg} pages...")


    for i in range(1, tot_pg + 1):
        url = f"https://api.themoviedb.org/3/discover/movie?include_adult=false&include_video=false&language=en-US&page={i}&release_date.gte={year}-01-01&release_date.lte={year}-12-31&region=US&sort_by=title.asc&vote_count.gte=100&with_release_type=2%7C3&with_runtime.gte=41"
        response = get_json(url, head)
        found = response.get("results", [])
        for entry in found:
            movID = entry["id"]

            if not movID in idb:
                idb.add(movID)

                poster = f"{poster_root}{entry['poster_path']}" if entry["poster_path"] else None
                name = entry["title"]
                lang = entry["original_language"]
                rel_date = entry["release_date"]
                pop = entry["popularity"]
                score = entry["vote_average"]

                mdb[movID] = {
                "title": name,
                "language": lang,
                "release": rel_date,
                "poster_url": poster,
                "pop_score": pop,
                "vt_avg": score
                }
            
        time.sleep(0.035)
    
    if not yrs:
        return
    
    cycle_request(yrs=yrs, idb= idb, mdb=mdb, head= head)


# Define argument variables
current_year = date.today().year
span = 10 if date.today().month > 6 else 11
today = date.today().isoformat()

recent = list(range(current_year, current_year - span, -1))
pvdecade = list(range(current_year - span, current_year - 2*span, -1))

# Create empty databases
db_pop = {}
db_det = {}
db_gen = {}
db_prod = {}
db_futpop = {}
movIDs = set()
futIDs = set()

# Set headers with authentication token
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=env_path)

tmdb_token = os.environ["TMDB_TOKEN"]

headers = {
    "accept": "application/json",
    "Authorization": f"Bearer {tmdb_token}"
}

# Set filters for requests
tmdb_filters = {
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
    "with_runtime.gte": 41,
    "with_release_type": "2|3",
    "sort_by": "primary_release_date.asc",
    "without_genres": 10770
}

# Request movie baseline data
tmdb_request_byyr(headers, "discover", "movie", pvdecade.copy(), movIDs, db_pop, tmdb_filters)
tmdb_request_byyr(headers, "discover", "movie", recent.copy(), movIDs, db_pop, tmdb_filters)
tmdb_request_future(headers, "discover", "movie", today, 2, futIDs, movIDs, db_futpop, future_filters)

# Request movie details
fetch_movie(headers, movIDs, db_det, db_gen, db_prod)
fetch_movie(headers, futIDs, db_det, db_gen, db_prod)


## ARTIFACT CODE. DELETE IF CHANGES ARE SUCCESSFUL
# cycle_request(yrs=pvdecade.copy(), idb= movIDs, mdb= db_pop, head= headers)
# cycle_request(yrs=recent.copy(), idb= movIDs, mdb= db_pop, head= headers)


# Convert to pandas dataframes
movie_pop = pd.DataFrame.from_dict(db_pop, orient="index")
movie_futurepop = pd.DataFrame.from_dict(db_futpop, orient="index")
movie_details = pd.DataFrame.from_dict(db_det, orient="index")
movie_genres = pd.DataFrame.from_dict(db_gen, orient="index")
movie_prodcomp = pd.DataFrame.from_dict(db_prod, orient="index")

# Orient indexes correctly
movie_pop.reset_index(names="movie_id", inplace=True)
movie_futurepop.reset_index(names="movie_id", inplace=True)
movie_details.reset_index(names="movie_id", inplace=True)
movie_genres.reset_index(names="movie_id", inplace=True)
movie_prodcomp.reset_index(names="company_id", inplace=True)

# Verify save location exists
Path("data").mkdir(parents=True, exist_ok=True)

# Save raw files for cleaning
movie_pop.to_csv('data/tmdb_ratings_raw.csv', index=False)
movie_futurepop.to_csv('data/tmdb_future-ratings_raw.csv', index=False)
movie_details.to_csv('data/tmdb_details_raw.csv', index=False)
movie_genres.to_csv('data/tmdb_genres_raw.csv', index=False)
movie_prodcomp.to_csv('data/tmdb_production-companies_raw.csv', index=False)

