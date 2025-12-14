import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output
import dash_bootstrap_components as dbc

# --------------------------------------------------
# LOAD & PREPROCESS DATA
# --------------------------------------------------
df = pd.read_csv("netflix_titles.csv")

# Clean date_added
df["date_added"] = df["date_added"].astype(str).str.strip()
df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")


# Duration split
def split_duration(val):
    if pd.isnull(val):
        return pd.NA, pd.NA
    p = val.split()
    return int(p[0]), p[1]

df["duration_value"], df["duration_unit"] = zip(*df["duration"].map(split_duration))
df["duration_value"] = pd.to_numeric(df["duration_value"], errors="coerce")

# Country cleaning
df["country"] = df["country"].fillna("Unknown")
df_country = (
    df["country"].str.split(",", expand=True)
      .stack()
      .str.strip()
      .reset_index(level=1, drop=True)
)
df_country.name = "country_clean"
df = df.join(df_country)

# Extract year-month
df["year_month"] = df["date_added"].dt.to_period("M").astype(str)

# --------------------------------------------------
# DASH APP INIT
# --------------------------------------------------
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.CYBORG],
    suppress_callback_exceptions=True
)
app.title = "Netflix Premium Dashboard"

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------
sidebar = html.Div(
    [
        html.H2("NETFLIX", style={"color": "#e50914", "text-align": "center"}),
        html.Hr(),

        dbc.Nav(
            [
                dbc.NavLink("Overview", href="/", active="exact"),
                dbc.NavLink("Visualizations", href="/visuals", active="exact"),
                dbc.NavLink("Trends", href="/trends", active="exact"),
            ],
            vertical=True,
            pills=True,
        ),
    ],
    style={
        "height": "100vh",
        "padding": "20px",
        "background-color": "#111",
        "position": "fixed",
        "width": "16%",
        "box-shadow": "2px 0 5px rgba(255,0,0,0.3)"
    },
)

# --------------------------------------------------
# KPI CARD TEMPLATE
# --------------------------------------------------
def create_kpi(title, value):
    return dbc.Card(
        dbc.CardBody([
            html.H6(title, style={"color": "white"}),
            html.H2(value, style={"color": "#e50914"}),
        ]),
        style={
            "background": "#1a1a1a",
            "border": "1px solid #333",
            "border-radius": "8px",
            "box-shadow": "0 0 12px rgba(255,0,0,0.4)",
        }
    )

# --------------------------------------------------
# MAIN CONTENT AREA
# --------------------------------------------------
content = html.Div(id="page_content",
                   style={"margin-left": "18%", "padding": "20px"})

app.layout = html.Div([
    dcc.Location(id="url"),
    sidebar,
    content
])


# --------------------------------------------------
# PAGE ROUTING
# --------------------------------------------------
@app.callback(
    Output("page_content", "children"),
    Input("url", "pathname")
)
def render_page(path):

    # ---------------- OverView Page ----------------
    if path == "/":
        total_titles = len(df)
        total_movies = (df["type"] == "Movie").sum()
        total_shows = (df["type"] == "TV Show").sum()
        avg_duration = round(df[df["duration_unit"] == "min"]["duration_value"].mean(), 1)
        total_countries = df["country_clean"].nunique()

        # Pie chart
        pie_df = df["listed_in"].value_counts().head(6).reset_index()
        pie_df.columns = ["genre", "count"]
        fig_pie = px.pie(
            pie_df, names="genre", values="count",
            hole=0.5, template="plotly_dark", title="Top Genres"
        )

        # Bar chart Movies vs TV Shows
        tdf = df["type"].value_counts().reset_index()
        tdf.columns = ["type", "count"]
        fig_type = px.bar(
            tdf, x="type", y="count",
            template="plotly_dark", title="Movie vs TV Show"
        )

        # Choropleth world map
        map_df = df["country_clean"].value_counts().reset_index()
        map_df.columns = ["country", "count"]
        fig_map = px.choropleth(
            map_df,
            locations="country",
            locationmode="country names",
            color="count",
            template="plotly_dark",
            color_continuous_scale="Reds",
            title="World Map — Titles per Country"
        )

        return html.Div([
            html.H1("📊 Overview", style={"color": "#ff4c4c"}),
            dbc.Row([
                dbc.Col(create_kpi("Total Titles", total_titles)),
                dbc.Col(create_kpi("Movies", total_movies)),
                dbc.Col(create_kpi("TV Shows", total_shows)),
                dbc.Col(create_kpi("Avg Duration (min)", avg_duration)),
                dbc.Col(create_kpi("Countries", total_countries)),
            ], className="mt-4"),
            html.Br(),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig_pie), width=6),
                dbc.Col(dcc.Graph(figure=fig_type), width=6),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig_map), width=12),
            ])
        ])

    # ---------------- Visualizations Page ----------------
    elif path == "/visuals":

        # Scatter plot
        fig_scatter = px.scatter(
            df[df["duration_unit"]=="min"],
            x="release_year",
            y="duration_value",
            color="listed_in",
            title="Duration vs Release Year",
            template="plotly_dark"
        )

        # Bar: Top 20 Countries
        cdf = df["country_clean"].value_counts().head(20).reset_index()
        cdf.columns = ["country", "count"]
        fig_country = px.bar(
            cdf, x="country", y="count",
            template="plotly_dark",
            title="Top 20 Countries by Titles"
        )

        return html.Div([
            html.H1("📈 Visualizations", style={"color": "#ff4c4c"}),
            dbc.Row([dbc.Col(dcc.Graph(figure=fig_scatter), width=12)]),
            dbc.Row([dbc.Col(dcc.Graph(figure=fig_country), width=12)]),
        ])

    # ---------------- Trends Page ----------------
    elif path == "/trends":

        ts_df = df["year_month"].value_counts().sort_index().reset_index()
        ts_df.columns = ["year_month", "count"]

        fig_ts = px.line(
            ts_df, x="year_month", y="count",
            markers=True, template="plotly_dark",
            title="Titles Added Over Time"
        )

        fig_hist = px.histogram(
            df, x="release_year",
            nbins=30,
            title="Distribution of Release Years",
            template="plotly_dark"
        )

        return html.Div([
            html.H1("📅 Trends", style={"color": "#ff4c4c"}),
            dbc.Row([dbc.Col(dcc.Graph(figure=fig_ts), width=12)]),
            dbc.Row([dbc.Col(dcc.Graph(figure=fig_hist), width=12)]),
        ])

    # ---------------- Default ----------------
    return html.H1("404 - Page Not Found", style={"color": "white"})


# --------------------------------------------------
# RUN SERVER
# --------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
