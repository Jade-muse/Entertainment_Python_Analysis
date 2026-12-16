import ast
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

import pandas as pd
import requests


class TMDBFetcher:
    ROOT = "https://api.themoviedb.org/3"
    POSTER = "https://image.tmdb.org/t/p/w500"

    def __init__(self, token: str):
        self.headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {token}"
        }
        # Base Datasets
        self.db_past = {}
        self.db_details = {}
        self.db_genres = {}
        self.db_production = {}
        self.db_anticipated = {}
        self.movieIDs= set()
        self.upcomingIDs = set()

        # Complete Database
        self.df_complete = None
        
        # Other Attributes
        self.today = date.today().isoformat()
        self.baseParameters = {"page": 1}
        self.baseURL = None
        self.span = []
    
    def __str__(self):
        if not self.span:
            yr_range = "Not set"
        elif isinstance(self.span[0], list):
            yr_range = f"{self.span[0][0]} to {self.span[-1][-1]}"
        else:
            yr_range = f"{self.span[0]} to {self.span[-1]}"
        
        add = ""
        if "release_date.lte" in self.baseParameters:
                add = f"(Films from {date.today().year} are included)"
            
        if self.df_complete is not None:
            return(
                f"TMDBFetcher (Endpoint: {self.baseURL or 'Not set'}) | "
                f"Current Filters: {self.baseParameters} | {add} |"
                f"Range of Years: {yr_range} | "
                f"Past Films: {len(self.movieIDs)}, Upcoming: {len(self.upcomingIDs)} | "
                "Pandas dataframes available and ready for export"
            )

        return (
            f"TMDBFetcher (Endpoint: {self.baseURL or 'Not set'}) | "
            f"Current Filters: {self.baseParameters} | "
            f"Range of Years: {yr_range} | "
            f"Past Movies: {len(self.movieIDs)}, Upcoming: {len(self.upcomingIDs)} | "
            "Pandas dataframes have not been generated"
        )

    def __repr__(self):
        dfa= self.df_complete is not None
        return f"<TMDBFetcher baseURL={self.baseURL!r} parameters={self.baseParameters!r} movies_cached={len(self.db_details)} df_created={dfa}>"
    
    def __len__(self):
        return len(self.movieIDs) + len(self.upcomingIDs)

    # METHODS

    # -- API Requests --
    def _get_json(self, url= None, parameters= None):
        '''
        A safeguard to catch any issues in the url or during request
        '''
        defined_url = url if url else self.baseURL
        if not defined_url:
            raise ValueError("No URL provided and self.baseURL is not set.")

        for _ in range(3):
            try:
                r = requests.get(defined_url, headers= self.headers, params=parameters, timeout=15)
                if r.status_code == 200:
                    return r.json()
            except requests.RequestException:
                pass
            time.sleep(1)
        return {}
    


    def _fetch_baseline(self, tot_pg:int, parameters: dict,  url= None):
        '''
        Pulls initial data from TMDB given set parameters and records any movies
        in a set period of time. Obeys TMDB usage guidelines. Separated by past or future calls. 
        '''
        if date.fromisoformat(parameters["release_date.lte"]) > date.today():
            for i in range(1, tot_pg + 1):
                params = {**parameters, "page": i}
                response = self._get_json(url= url, parameters= params)
                found = response.get("results", [])
                for entry in found:
                    movID = entry["id"]

                    if (not movID in self.upcomingIDs) and (not movID in self.movieIDs):
                        self.upcomingIDs.add(movID)

                        poster = f"{self.POSTER}{entry.get('poster_path')}" if entry.get("poster_path") else None
                        name = entry.get("title")
                        lang = entry.get("original_language")
                        rel_date = entry.get("release_date")
                        pop = entry.get("popularity")

                        self.db_anticipated[movID] = {
                            "title": name,
                            "language": lang,
                            "release": rel_date,
                            "poster_url": poster,
                            "pop_score": pop,
                        }
                        
                time.sleep(0.035)

        else:
            for i in range(1, tot_pg + 1):
                params = {**parameters, "page": i}
                response = self._get_json(url= url, parameters= params)
                found = response.get("results", [])
                for entry in found:
                    movID = entry["id"]

                    if (not movID in self.movieIDs) and (not movID in self.upcomingIDs):
                        self.movieIDs.add(movID)

                        poster = f"{self.POSTER}{entry.get('poster_path')}" if entry.get("poster_path") else None
                        name = entry.get("title")
                        lang = entry.get("original_language")
                        rel_date = entry.get("release_date")
                        pop = entry.get("popularity")
                        score = entry.get("vote_average")

                        self.db_past[movID] = {
                            "title": name,
                            "language": lang,
                            "release": rel_date,
                            "poster_url": poster,
                            "pop_score": pop,
                            "vt_avg": score
                        }
                
                time.sleep(0.035)



    def _fetch_base_loop(self, decade: list, check= True):
        """
        Fetches data from TMDB for a given set of years. 
        For a movie request, see _fetch_details
        """
        if not self.span:
            raise ValueError("self.span is empty: A range of years is required")

        # Only records data from movies prior to the current day is span is set to past
        if ("release_date.lte" in self.baseParameters
            and date.fromisoformat(self.baseParameters["release_date.lte"]) <= date.today()
            and check
        ):
            yrdata = self._get_json(parameters= self.baseParameters)
            tot_pg = yrdata.get("total_pages", 0)
            print(f"Fetching recorded movies from {date.today().year}: {tot_pg} pages...")

            self._fetch_baseline(tot_pg= tot_pg, parameters= self.baseParameters)
    
        # Catches any data remaining in the year if span is set to future films
        if ("release_date.lte" in self.baseParameters
            and date.fromisoformat(self.baseParameters["release_date.lte"]) > date.today()
            and check
        ):
            yrdata = self._get_json(parameters= self.baseParameters)
            tot_pg = yrdata.get("total_pages", 0)
            print(f"Fetching remaining movies from {date.today().year}: {tot_pg} pages...")

            self._fetch_baseline(tot_pg= tot_pg, parameters= self.baseParameters)

        # Loop over 10 years of data and store in datasets (db)
        for year in decade:
            set_params = {**self.baseParameters}
            set_params.update({
                "release_date.gte": f"{year}-01-01", 
                "release_date.lte": f"{year}-12-31"
            })

            yrdata = self._get_json(parameters= set_params)
            tot_pg = yrdata.get("total_pages", 0)
            print(f"Fetching {year}: {tot_pg} pages...")

            self._fetch_baseline(tot_pg= tot_pg, parameters= set_params)



    def _fetch_details(self, type: Literal['past', 'future']):
        '''
        Gets detailed information given a TMDB movie ID. Reports progress over time
        Separated by past and future calls
        '''
        if type == 'past':
            idDB = self.movieIDs
        elif type == 'future':
            idDB = self.upcomingIDs
        
        print("\nFetching movie details:")
        print("Progress: 0%")

        total = len(idDB)
        for idx, i in enumerate(idDB, start=1):
            if i in self.db_details:
                continue

            if idx % 100 == 0 or idx == total:
                print(f"Progress: {idx / total:.0%}")

            new = f"{self.ROOT}/movie/{i}"
            curr = self._get_json(url= new)
            if not curr:
                continue

            # db1: id, status, runtime, budg, rev, gain(est_profit), comp_ids
            id = curr["id"]
            s = curr["status"]
            run = curr["runtime"]
            bud = curr["budget"]
            rev = curr["revenue"]
            gain = (rev - (2*bud)) / 1_000_000
            production = [c["id"] for c in curr.get("production_companies", [])]

            self.db_details[id] = {
                "status": s,
                "runtime_mins": run,
                "budget": bud,
                "revenue": rev,
                "est_profit": gain,
                "companies": production
            }

            # db2: id, genres[name]
            gen = [g["name"] for g in curr.get("genres", [])]

            self.db_genres[id] = {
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

            self.db_production.update({
                c["id"]: {
                    "name": c["name"],
                    "location": (
                        country_lookup.get(c["origin_country"], c["origin_country"])
                        if len(country_lookup.get(c["origin_country"], c["origin_country"])) >= len(self.db_production.get(c["id"], {}).get("location", ""))
                        else self.db_production[c["id"]]["location"]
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
        print("Complete\n")
    


    # -- Pandas dataframe cleaning --
    @staticmethod
    def _parse_company_ids(val):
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



    def _merge_tmdb_data(self):
        ratings = self.df_past
        future = self.df_anticipated
        details = self.df_details
        genres = self.df_genres
        companies_lookup = self.df_production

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

        parsed_ids = df["companies"].apply(self._parse_company_ids)

        df["company_names"] = parsed_ids.apply(
            lambda ids: ", ".join(
                name_map[str(i)]
                for i in ids
                if str(i) in name_map and pd.notna(name_map[str(i)])
            )
        )

        df["company_locations"] = parsed_ids.apply(
            lambda ids: ", ".join(
                str(loc_map[str(i)]).strip() if str(loc_map[str(i)]).strip() else "NONE"
                for i in ids
                if str(i) in loc_map and pd.notna(loc_map[str(i)])
            )
        )

        self.df_complete_raw = df



    def _clean_tmdb_data(self):
        df = self.df_complete_raw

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
        
        # rename/recalculate columns to be in terms of millions
        df = df.rename(columns={
            "budget": "budget_mil",
            "revenue": "revenue_mil",
            "est_profit": "est_profit_mil"
        })

        df[["budget_mil", "revenue_mil"]] /= 1_000_000

        df.drop(columns=["companies"], inplace=True, errors= "ignore")

        col_order = [
            "movie_id", "title", "release", "language", "status",
            "genres", "runtime_mins", "budget_mil", "revenue_mil", "est_profit_mil",
            "pop_score", "vt_avg", "company_names", "company_locations", "poster_url"
        ]
        self.df_complete = df[col_order]



    def _validate_tmdb_data(self):
        '''
        Produces validation text to observe status of a produced dictionary after cleaning
        Used by the method fetch_data
        '''
        df = self.df_complete

        print("\n--- DATA VALIDATION ---")

        # Check movie IDs
        assert df["movie_id"].notna().all(), "Missing movie IDs found"
        assert not df["movie_id"].duplicated().any(), "Duplicate movies found"

        print(f"Unique movies: {df['movie_id'].nunique():,}")

        # Check missing values
        print("\nMissing values (top 20 columns):")
        print(
            df.isna().sum()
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


        # Merge checks
        print("\nMerge checks:")

        for col in ["genres", "vt_avg", "company_names"]:
            if col in df.columns:
                print(f"Missing {col}: {df[col].isna().sum():,}")



## DOUBLE CHECK FUNCTIONALITY
    def _create_profitability_data(self):
        """
        Keeps released, English-language movies with at least one
        production company located in the United States, complete
        financial information, and available genre information.
        """
        df = self.df_complete

        self.df_profit = df[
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



    # -- User available methods --
    def build_range(self, type: Literal['past', 'future'], numyrs: int):
        '''
        A range of data is built using the current day as a baseline
        type indicates the direction of the range
        numyrs tells how many years will be fetched, including the current year

        myObj.build_range('past', 35) grabs yesterday to 35 years prior
        '''
        # If past is selected, generates a list of lists containing 10 years each
        if type == 'past':
            if (date.today() - timedelta(days=1)).year == date.today().year:
                new_params = {
                    "release_date.gte": f"{date.today().year}-01-01",
                    "release_date.lte": f"{(date.today() - timedelta(days=1)).isoformat()}" 
                }
                self.baseParameters.update(new_params)
            else:
                self.baseParameters.pop("release_date.gte", None)
                self.baseParameters.pop("release_date.lte", None)

            if numyrs <= 10:
                self.span = list(range(date.today().year - 1, date.today().year - numyrs -1, -1))
            else:
                years = list(range(date.today().year -1 , date.today().year - numyrs -1, -1))
                self.span = [years[i:i + 10] for i in range(0, len(years), 10)]

        # If future is selected, additional parameters are added to self.baseParameters
        # Detected in _fetch_baseline_loop
        elif type == 'future':
            if (date.today() + timedelta(days=1)).year != (date.today().year + 1):
                new_params = {
                    "release_date.gte": f"{(date.today() + timedelta(days=1)).isoformat()}", 
                    "release_date.lte": f"{date.today().year}-12-31"
                }
                self.baseParameters.update(new_params)
            else:
                self.baseParameters.pop("release_date.gte", None)
                self.baseParameters.pop("release_date.lte", None)

            if numyrs <= 10:
                self.span = list(range(date.today().year + 1, date.today().year + numyrs + 1))
            else:
                years = list(range(date.today().year + 1, date.today().year + numyrs + 1))
                self.span = [years[i:i + 10] for i in range(0, len(years), 10)]



    def build_parameters(self, filters: dict):
        '''
        Filters the user wants to use are added here
        Because of how build_range operates, any other date parameter is rejected

        myObj.build_parameters(myFilterDict) adds the provided filters into self.baseParameters
        '''
        # Catches any parameter conflictions for methods in the class
        conflictparms = ("release_date.lte", "release_date.gte", "primary_release_date.gte", "primary_release_date.lte", "year", "primary_release_year")
        if any(key in filters for key in conflictparms):
            raise ValueError("Parameter conflct: Class operates using release_date. Filters cannot contain possible conflicting parameters")

        # Updates parameters based on 
        self.baseParameters.update(filters)



    def build_url(self, source: Literal['discover', 'search'], endpoint: Literal["movie", "tv", "person", "company", "multi"]):
        '''
        Builds url dependent on whether performing a search or discovering films
        Filters must be set prior to its run

        myObject.build_url('discover', 'movie') sets self.base_url to indicated type
        '''
        if source == "discover":
            if not endpoint == "movie" and not endpoint == "tv":
                raise ValueError("Incorrect endpoint. Discover only uses 'movie' or 'tv'.")
            self.baseURL = f"{self.ROOT}/discover/{endpoint}"
        elif source == "search":
            if "query" not in self.baseParameters:
                raise ValueError("Missing: 'query' term is required for Search.")
            self.baseURL = f"{self.ROOT}/search/{endpoint}"
        else:
            raise ValueError(f"Invalid option '{source}'. Must be either 'search' or 'discover'.")



    def fetch_data(self):
        '''
        Using previously established filters, range, and url, data is fetched from TMDB
        First, all possible IDs and basic information are recorded
        Second, remaining details from each film are stored
        Third, the data is stored in pandas dataframes, cleaned, and verified

        myObj.fetch_data() finds and stores all data narrowed by class attributes
        '''
        # Obtain Data
        if self.span and isinstance(self.span[0], list):
            for idx, years in enumerate(self.span):
                self._fetch_base_loop(decade= years, check= (idx==0))
        else:
            self._fetch_base_loop(decade= self.span)
        
        self._fetch_details(type= 'past')
        self._fetch_details(type= 'future')

        # Store datasets as pandas dataframes, orient and sort
        self.df_past = pd.DataFrame.from_dict(self.db_past, orient="index")
        self.df_anticipated = pd.DataFrame.from_dict(self.db_anticipated, orient="index")
        self.df_details = pd.DataFrame.from_dict(self.db_details, orient="index")
        self.df_genres = pd.DataFrame.from_dict(self.db_genres, orient="index")
        self.df_production = pd.DataFrame.from_dict(self.db_production, orient="index")

        # Orient
        self.df_past.reset_index(names="movie_id", inplace=True)
        self.df_anticipated.reset_index(names="movie_id", inplace=True)
        self.df_details.reset_index(names="movie_id", inplace=True)
        self.df_genres.reset_index(names="movie_id", inplace=True)
        self.df_production.reset_index(names="company_id", inplace=True)

        # Sort by proper ID
        if not self.df_past.empty:
            self.df_past.sort_values("release", inplace= True)
        if not self.df_anticipated.empty:
            self.df_anticipated.sort_values("release", inplace= True)
        self.df_details.sort_index(inplace= True)
        self.df_genres.sort_index(inplace= True)
        self.df_production.sort_index(inplace= True)

        # Merge raw datasets
        self._merge_tmdb_data()

        # Clean dataset
        self._clean_tmdb_data()

        # Validate cleaned dataset
        self._validate_tmdb_data()

        # Create and save profitability subset
        self._create_profitability_data()
    
        print("\nPandas dataframes created. Reference using classObj.df_[name]")



    def export_csv(self, all= False):
        '''
        Exports panda dataframes to csv files under specific folder names.
        Includes all option to export all raw files as well

        myObj.export_csv(all= True) exports all cleaned datasets into the folder "data"
            and raw datasets into the subfolder "raw"
        '''
        Path("data").mkdir(parents=True, exist_ok=True)
        self.df_complete.to_csv('data/tmdb_data.csv', index=False)
        self.df_profit.to_csv('data/tmdb_profitability.csv', index=False)

        if all:
            Path("data/raw").mkdir(parents=True, exist_ok=True)
            self.df_complete_raw.to_csv('data/raw/tmdb_full-data_raw.csv', index=False)
            self.df_past.to_csv('data/raw/tmdb_past-data_raw.csv', index=False)
            self.df_anticipated.to_csv('data/raw/tmdb_future-data_raw.csv', index=False)
            self.df_details.to_csv('data/raw/tmdb_movie-details_raw.csv', index=False)
            self.df_genres.to_csv('data/raw/tmdb_genres_raw.csv', index=False)
            self.df_production.to_csv('data/raw/tmdb_production-companies_raw.csv', index=False)