import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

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


def get_json(url, headers):
    '''
    A safeguard provided by Gemini AI
    '''
    for _ in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1)
    return {}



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
                date = entry["release_date"]
                pop = entry["popularity"]
                score = entry["vote_average"]

                mdb[movID] = {
                "title": name,
                "language": lang,
                "release": date,
                "poster_url": poster,
                "pop_score": pop,
                "vt_avg": score
                }
            
        time.sleep(0.035)
    
    if not yrs:
        return
    
    cycle_request(yrs=yrs, idb= idb, mdb=mdb, head= head)



def detail_request(root:str, head, ids:set[int], details:dict, genres:dict, companies:dict):
    print("Fetching movie details:")
    total = len(ids)

    for idx, i in enumerate(ids, start=1):
        if idx % 100 == 0 or idx == total:
            print(f"Progress: {idx / total:.0%} ({idx}/{total})")

        url = f"{root}/movie/{i}"
        curr = get_json(url, head)
        if not curr:
            continue

        # db1: id, status, runtime, budg, rev, est_profit (rev - 2.25xbudg), comp_ids
        id = curr["id"]
        s = curr["status"]
        run = curr["runtime"]
        bud = curr["budget"]
        rev = curr["revenue"]
        gain = rev - (2.25*bud)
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



# Define needed parameters
recent = [2026, 2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016]
pvdecade = [2015, 2014, 2013, 2012, 2011, 2010, 2009, 2008, 2007, 2006]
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


## Requests for last 20 years (2006-2026)
cycle_request(yrs=pvdecade.copy(), idb= movIDs, mdb= db_pop, head= headers)
cycle_request(yrs=recent.copy(), idb= movIDs, mdb= db_pop, head= headers)

# Request for the next 2 years (Dec 2026 - 2028)
furl="https://api.themoviedb.org/3/discover/movie?include_adult=false&include_video=false&language=en-US&page=1&release_date.gte=2026-12-16&release_date.lte=2028-12-31&region=US&sort_by=primary_release_date.asc&with_release_type=2%7C3&with_runtime.gte=41&without_genres=10770"
poster_root = "https://image.tmdb.org/t/p/w500" # will need a separate request without auth key to find and store actual jpg.

fdata = get_json(furl, headers)
tot_pg = fdata.get("total_pages", 0)

for i in range(1, tot_pg + 1):
    url = f"https://api.themoviedb.org/3/discover/movie?include_adult=false&include_video=false&language=en-US&page={i}&release_date.gte=2026-12-16&release_date.lte=2028-12-31&region=US&sort_by=primary_release_date.asc&with_release_type=2%7C3&with_runtime.gte=41&without_genres=10770"
    response = get_json(url, headers)
    found = response.get("results", [])
    for entry in found:
        movID = entry["id"]

        if (not movID in futIDs) and (not movID in movIDs):
            futIDs.add(movID)

            poster = f"{poster_root}{entry['poster_path']}" if entry["poster_path"] else None
            name = entry["title"]
            lang = entry["original_language"]
            date = entry["release_date"]
            pop = entry["popularity"]

            db_futpop[movID] = {
                "title": name,
                "language": lang,
                "release": date,
                "poster_url": poster,
                "pop_score": pop,
            }
            
    time.sleep(0.035)

## Obtain movie details:
detail_request(root= "https://api.themoviedb.org/3", head= headers, ids= movIDs, details= db_det, genres= db_gen, companies= db_prod)
detail_request(root= "https://api.themoviedb.org/3", head= headers, ids= futIDs, details= db_det, genres= db_gen, companies= db_prod)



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

# TEMPORARY - Save raw csv files for review
movie_pop.to_csv('data/tmdb_ratings_raw.csv', index=False)
movie_futurepop.to_csv('data/tmdb_future-ratings_raw.csv', index=False)
movie_details.to_csv('data/tmdb_details_raw.csv', index=False)
movie_genres.to_csv('data/tmdb_genres_raw.csv', index=False)
movie_prodcomp.to_csv('data/tmdb_production-companies_raw.csv', index=False)

# TBD: Joining and NA checks
## If a movie's production IDs do not match existing IDs, we need to correct the NA to "New Company"
## Verify joins by ID result in the correct data
