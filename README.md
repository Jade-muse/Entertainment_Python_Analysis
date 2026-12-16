The README should describe the project and package, link to the published website, and explain how to install the package and reproduce the main results.

- Overall Question: What determines a movie being profitable?
- Smaller Scope: How does a movie's genres predict lifetime profits?
- Applied Scope: Using a regression model's coeffecients, how much lifetime profit do we expect movies in the next two years to make?

Goals in the next week:
- [ ] Universalize current programs into a publishable package
- [ ] Further analyze and finalize parameters
- [ ] Begin building regression model
- [ ] Submit project update by Friday

Tasks:
- clean up repo
- finish technical report
- tutorial
- documentation
- dallin: render all the qmds and deploy the streamlit app
      - link the streamlit app here in this readme and in the website



**streamlit app Instructions:**
https://share.streamlit.io/deploy

1. Sign in using your GitHub account.
2. Click Create app.
3. Select Yup, I have an app.
4. Choose your GitHub repository.
5. Select the branch (probably main).
6. Enter the path to your Streamlit file (e.g. app.py).
7. Click Deploy.
Streamlit will install your requirements and launch your app. 
Streamlit Docs+1

Step 3: Get your app URL
Once deployment succeeds, Streamlit will give you a URL that looks something like:

https://your-app-name.streamlit.app

That's the link you want! You can share it with anyone, and they can use your app without downloading anything.
Step 4: Add the link to your GitHub Pages website
In your GitHub Pages project, add a link wherever you want people to access your app.

For example, in Markdown:
[Explore the Interactive Movie Analysis](https://your-app-name.streamlit.app)


Or in HTML:
<a href="https://your-app-name.streamlit.app" target="_blank">
    Explore the Interactive Movie Analysis
</a>


Your GitHub Pages site will link visitors to the live Streamlit app.






-- **Rough draft of the readme:** --

# Entertainment Python Analysis: Movie Profitability

## Project Overview

This project uses data from [The Movie Database (TMDB)](https://www.themoviedb.org/) API to explore factors associated with movie profitability. The analysis focuses on how movie genres, production budgets, audience ratings, and release years relate to estimated profit.

The project includes:
- A Python package for collecting, cleaning, and preparing TMDB movie data.
- Exploratory data analysis and a technical report.
- An interactive Streamlit application for exploring movie profitability.
- A Quarto website presenting the project and its documentation.

## Project Links

- **Published Website:** [Insert website URL]
- **Interactive Streamlit App:** [Insert Streamlit URL]
- **GitHub Repository:** https://github.com/Jade-muse/Entertainment_Python_Analysis
- **Python Package:** https://pypi.org/project/py-ent-jadedev/

## Repository Organization

| Directory/File | Description |
|---|---|
| `src/` | Python package source code. |
| `script/` | Supporting data collection and processing scripts. |
| `data/` | Contains cleaned movie datasets. |
| `docs/` | Rendered Quarto website. |
| `technical_report.qmd` | Technical report documenting the analysis and findings. |
| `documentation.qmd` | Python package documentation. |
| `tutorial.qmd` | Package usage tutorial. |
| `pyproject.toml` | Project configuration and dependencies. |
| `uv.lock` | Locked dependency versions. |

## Data Sources and Files

Movie data was collected through the TMDB API using the `py-ent-jadedev` package.

**Collection date:** Dec 14, 2026

The repository contains the following types of data:

- **Prepared data:** Cleaned movie datasets, including `tmdb_data.csv` and `tmdb_profitability.csv`, used for analysis.
- **Generated files:** Visualizations, rendered reports, and website files produced during analysis and publication.

The profitability dataset includes released, English-language movies with at least one U.S.-based production company and nonmissing budget, revenue, estimated profit, and genre information. Movies with negative estimated profit are retained.

### Data Dictionary

| Variable | Description |
|---|---|
| `movie_id` | Unique TMDB movie identifier. |
| `title` | Movie title. |
| `release` | Movie release date. |
| `language` | Original language. |
| `status` | Movie release status. |
| `genres` | List of movie genres. |
| `runtime_mins` | Runtime in minutes. |
| `budget_mil` | Production budget in millions of U.S. dollars. |
| `revenue_mil` | Box office revenue in millions of U.S. dollars. |
| `est_profit_mil` | Estimated profit in millions of U.S. dollars. |
| `pop_score` | TMDB popularity score. |
| `vt_avg` | Average audience rating. |
| `company_names` | Associated production company names. |
| `company_locations` | Locations of associated production companies. |
| `poster_url` | Movie poster URL. |

Estimated profit is defined as:

$\text{Estimated Profit} = \text{Revenue} - 2(\text{Budget})$

This is an approximation used for the project's analysis, not actual studio profit. Budget and revenue values reported as zero are treated as missing.

## Installation and API Setup

Install the published package using pip:

```bash
pip install py-ent-jadedev
```

The package requires a TMDB API token to collect movie data. Create a token through your TMDB account and store it in an environment variable named `TMDB_API_TOKEN`.

For example, in Windows PowerShell:

```powershell
$env:TMDB_API_TOKEN = "your_token"
```

On macOS/Linux:

```bash
export TMDB_API_TOKEN="your_token"
```

Do not commit API tokens, passwords, or `.env` files containing credentials to the repository.

## Reproducing the Analysis

Clone the repository:

```bash
git clone https://github.com/Jade-muse/Entertainment_Python_Analysis.git
cd Entertainment_Python_Analysis
```

Install the project dependencies using the repository's dependency configuration:

```bash
uv sync
```

To collect and prepare movie data using the package:

```python
import os
from py_ent_jadedev import TMDBFetcher

tmdb_token = os.getenv("TMDB_API_TOKEN")

movie_data = TMDBFetcher(tmdb_token)

movie_data.build_range("past", 20)
movie_data.build_parameters(filters)
movie_data.build_url("discover", "movie")
movie_data.fetch_data()

df = movie_data.df_complete

# Export prepared datasets
movie_data.export_csv()
```

The `filters` variable should contain the collection filters used in the project. Refer to the package documentation for details about the available methods and parameters.

To export raw and intermediate files as well:

```python
movie_data.export_csv(all=True)
```

To reproduce the interactive application, run:

```bash
streamlit run app.py
```

The application uses the prepared profitability dataset. Reproducing the analysis from the included prepared data does not require an API token. Collecting a new dataset does require a valid TMDB API token and may produce different results as TMDB information changes over time.

## Attribution

This product uses the TMDB API but is not endorsed or certified by TMDB.

Movie data is provided by [The Movie Database (TMDB)](https://www.themoviedb.org/).
