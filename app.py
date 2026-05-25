# ================= IPL BROADCAST + FULL ANALYTICS =================

import streamlit as st
import pandas as pd
import plotly.express as px
import base64
import os

st.set_page_config(page_title="IPL Dashboard", layout="wide")

# -------- TEAM THEMES --------
TEAM_THEMES = {

    "Mumbai Indians": {
        "color": "#004BA0",
        "logo": "logos/MI.png"
    },

    "Chennai Super Kings": {
        "color": "#fdb913",
        "logo": "logos/CSK.png"
    },

    "Royal Challengers Bangalore": {
        "color": "#d71920",
        "logo": "logos/RCB.png"
    },

    "Kolkata Knight Riders": {
        "color": "#3a225d",
        "logo": "logos/KKR.png"
    },

    "Delhi Capitals": {
        "color": "#17479e",
        "logo": "logos/DC.png"
    },

    "Sunrisers Hyderabad": {
        "color": "#ff822a",
        "logo": "logos/SRH.png"
    },

    "Punjab Kings": {
        "color": "#dd1f2d",
        "logo": "logos/PBKS.png"
    },

    "Rajasthan Royals": {
        "color": "#ea1a85",
        "logo": "logos/RR.png"
    },

    "Lucknow Super Giants": {
        "color": "#00AEEF",
        "logo": "logos/LSG.png"
    },

    "Gujarat Titans": {
        "color": "#1C1C1C",
        "logo": "logos/GT.png"
    }
}

# -------- BACKGROUND --------
def set_bg(image_file):
    if os.path.exists(image_file):
        with open(image_file, "rb") as f:
            encoded = base64.b64encode(f.read()).decode()
    else:
        encoded = ""

    st.markdown(f"""
    <style>
    .stApp {{
        background:
        linear-gradient(rgba(0,0,0,0.5), rgba(0,0,0,0.6)),
        url("data:image/jpg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}

    .glass {{
        background: rgba(255,255,255,0.10);
        backdrop-filter: blur(18px);
        border-radius: 20px;
        padding: 20px;
        border: 1px solid rgba(255,255,255,0.2);
        margin-bottom: 20px;
    }}

    </style>
    """, unsafe_allow_html=True)

set_bg("background.jpg")

@st.cache_data
def load_data():
    import json
    import os
    import pandas as pd

    data_path = "ipl_json"
    all_data = []

    for file in os.listdir(data_path):
        if file.endswith(".json"):

            with open(os.path.join(data_path, file), encoding="utf-8") as f:
                match = json.load(f)

                match_id = file   # ✅ UNIQUE MATCH ID

                info = match.get('info', {})
                teams = info.get('teams', [])
                city = info.get('city', '')
                winner = info.get('outcome', {}).get('winner', '')

                dates = info.get('dates', [])
                year = int(dates[0].split("-")[0]) if dates else 0

                if len(teams) < 2:
                    continue

                for inning in match.get('innings', []):

                    batting_team = inning.get('team', '')
                    bowling_team = teams[1] if batting_team == teams[0] else teams[0]

                    # -------- TEAM NAME FIX --------

                    team_mapping = {
                  "Delhi Daredevils": "Delhi Capitals",
                  "Kings XI Punjab": "Punjab Kings",
                  "Deccan Chargers": "Sunrisers Hyderabad"
                 }

                batting_team = team_mapping.get(
                batting_team,
                batting_team
                )

                bowling_team = team_mapping.get(
                bowling_team,
                bowling_team
              )

                for over in inning.get('overs', []):
                        over_num = over.get('over', 0)

                        for ball_index, delivery in enumerate(over.get('deliveries', [])):
                            ball_num = ball_index + 1

                            runs = delivery.get('runs', {}).get('total', 0)
                            batter = delivery.get('batter', '')
                            bowler = delivery.get('bowler', '')

                            wicket = 1 if 'wickets' in delivery else 0

                            all_data.append({
                                "match_id": match_id,   # ✅ KEY FIX
                                "batting_team": batting_team,
                                "bowling_team": bowling_team,
                                "over": over_num,
                                "ball": ball_num,
                                "runs": runs,
                                "player": batter,
                                "bowler": bowler,
                                "wickets": wicket,
                                "city": city,
                                "year": year,
                                "winner": winner
                            })

    df = pd.DataFrame(all_data)

    if df.empty:

        
        return df

    # -------- FIXED FEATURE ENGINEERING --------
    df['ball_id'] = df['over'] * 6 + df['ball']

    df['total_runs'] = df.groupby(['match_id','batting_team'])['runs'].cumsum()

    df['balls_left'] = 120 - df['ball_id']

    df['runs_left'] = df.groupby(['match_id','batting_team'])['runs'].transform('sum') - df['total_runs']

    df['cur_run_rate'] = df['total_runs'] / (df['ball_id']/6 + 1)

    df['req_run_rate'] = df['runs_left'] / (df['balls_left']/6 + 1)

    df['target_runs'] = df.groupby(['match_id','batting_team'])['runs'].transform('sum')

    df['result'] = (df['runs_left'] <= 0).astype(int)

    df = df.fillna(0)

    return df
    # -------- CREATE DATAFRAME --------
    df = pd.DataFrame(all_data)

    # -------- FEATURE ENGINEERING --------

    # Ball ID (total balls faced)
    df['ball_id'] = df['over'] * 6 + df['ball']

    # Total runs per innings
    df['total_runs'] = df.groupby(['batting_team']).runs.cumsum()

    # Balls left
    df['balls_left'] = 120 - df['ball_id']

    # Runs left (target approximation per innings)
    df['runs_left'] = df.groupby(['batting_team'])['runs'].transform('sum') - df['total_runs']

    # Run rates
    df['cur_run_rate'] = df['total_runs'] / (df['ball_id']/6 + 1)
    df['req_run_rate'] = df['runs_left'] / (df['balls_left']/6 + 1)

    # Target runs
    df['target_runs'] = df.groupby(['batting_team'])['runs'].transform('sum')

    # Clean data
    df = df.fillna(0)

    return df
ipl = load_data()

st.write("Dataset Loaded:", ipl.shape)

# -------- MULTI-YEAR FILTER --------
years = sorted(ipl['year'].unique())

selected_years = st.sidebar.multiselect(
    "📅 Select Years",
    years,
    default=years[-3:]
)

# Apply filter
filtered_year_df = ipl[ipl['year'].isin(selected_years)]


# -------- SIDEBAR --------
st.sidebar.title("🏏 Match Setup")

teams = sorted(set(ipl['batting_team'].unique()))

team1 = st.sidebar.selectbox("🏏 Team 1", teams)
team2 = st.sidebar.selectbox(
    "🏏 Team 2",
    [t for t in teams if t != team1]
)

theme = TEAM_THEMES.get(team1, {"color": "#00ffff"})
primary_color = theme["color"]

# -------- LOGO LOADER --------
def load_logo(path):

    if os.path.exists(path):
        return path

    return "logos/default.png"

team1_logo = TEAM_THEMES.get(team1, {}).get("logo", "")
team2_logo = TEAM_THEMES.get(team2, {}).get("logo", "")

# -------- FILTER DATA --------
df = filtered_year_df[
    (
        (filtered_year_df['batting_team'] == team1) &
        (filtered_year_df['bowling_team'] == team2)
    ) |
    (
        (filtered_year_df['batting_team'] == team2) &
        (filtered_year_df['bowling_team'] == team1)
    )
].copy()

# -------- FALLBACK --------
if df.empty:

    st.warning("⚠️ No matches found in selected years.")

    df = ipl[
        (
            (ipl['batting_team'] == team1) &
            (ipl['bowling_team'] == team2)
        ) |
        (
            (ipl['batting_team'] == team2) &
            (ipl['bowling_team'] == team1)
        )
    ].copy()

    st.info("📊 Showing all available years.")
if df.empty:
    st.warning("⚠️ No matches found for selected teams and year. Try changing filters.")
# -------- SELECT A SINGLE MATCH --------
match_ids = df['match_id'].unique()

match_options = (
    df.groupby('match_id')
    .first()[['batting_team','bowling_team','year']]
)

match_options['label'] = (
    match_options['batting_team']
    + " vs "
    + match_options['bowling_team']
    + " ("
    + match_options['year'].astype(str)
    + ")"
)

selected_match = st.sidebar.selectbox(
    "🎯 Select Match",
    match_options.index,
    format_func=lambda x: match_options.loc[x, 'label']
)

match_df = df[df['match_id'] == selected_match].copy()

for col in ['runs_left','wickets','balls_left','req_run_rate','cur_run_rate','target_runs','result']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

df = df.dropna()

# -------- REAL MATCH CALCULATIONS --------
if not match_df.empty:

    latest = match_df.sort_values('ball_id').iloc[-1]

    target = int(latest['target_runs'])
    runs_scored = int(latest['total_runs'])
    runs_left = int(latest['runs_left'])
    wickets = int(match_df['wickets'].sum())
    balls_left = int(latest['balls_left'])

    overs = round((latest['ball_id']) / 6, 1)

    crr = round(latest['cur_run_rate'], 2)
    rrr = round(latest['req_run_rate'], 2)

    # Better win probability (dynamic)
    win_prob = max(0, min(100, 100 - (rrr * 5)))

else:
    target = runs_scored = wickets = overs = rrr = crr = win_prob = 0
    balls_left = runs_left = 0

# -------- SCOREBOARD --------
col1, col2, col3 = st.columns([1,2,1])

with col1:
    st.image(load_logo(team1_logo), width=220)

with col2:
    st.markdown(f"""
    <div style="
    background: rgba(255,255,255,0.12);
    backdrop-filter: blur(20px);
    padding: 20px;
    border-radius: 20px;
    text-align:center;
    color:white;
    border: 2px solid {primary_color};
    ">

    🏏 {team1} vs {team2} <br>
    📅 Years: {list(map(int, selected_years))} <br>
    📍 Matches: {df['match_id'].nunique()}

    </div>
    """, unsafe_allow_html=True)

with col3:
    st.image(load_logo(team2_logo), width=220)

# -------- WIN PROBABILITY --------
# -------- HEAD TO HEAD WIN ANALYSIS --------

st.markdown("## 🏆 Head-to-Head Win Analysis")

team1_wins = (
    df[df['winner'] == team1]['match_id']
    .nunique()
)

team2_wins = (
    df[df['winner'] == team2]['match_id']
    .nunique()
)

total_matches = (
    df['match_id']
    .nunique()
)

if total_matches > 0:

    team1_prob = round((team1_wins / total_matches) * 100, 1)
    team2_prob = round((team2_wins / total_matches) * 100, 1)

else:
    team1_prob = 0
    team2_prob = 0

colA, colB = st.columns(2)

with colA:
    st.metric(
        label=f"{team1} Win %",
        value=f"{team1_prob}%"
    )

with colB:
    st.metric(
        label=f"{team2} Win %",
        value=f"{team2_prob}%"
    )

# -------- VISUAL BAR --------

win_df = pd.DataFrame({
    "Team":[team1, team2],
    "Win %":[team1_prob, team2_prob]
})

fig = px.bar(
    win_df,
    x="Team",
    y="Win %",
    color="Team",
    title="Head-to-Head Winning Percentage"
)

st.plotly_chart(fig, use_container_width=True)

# ================= ANALYTICS =================

# 1 Team Participation
st.markdown('<div class="glass">', unsafe_allow_html=True)
team_participation = pd.concat([ipl['batting_team'], ipl['bowling_team']]).value_counts().reset_index()
team_participation.columns = ['Team', 'Matches']
st.plotly_chart(px.bar(team_participation, x='Team', y='Matches', title="Team Participation"))
st.markdown('</div>', unsafe_allow_html=True)

# 2 City Matches
st.markdown('<div class="glass">', unsafe_allow_html=True)
city = ipl['city'].value_counts().head(10).reset_index()
city.columns = ['City','Matches']
st.plotly_chart(px.bar(city, x='City', y='Matches', title="Top Cities"))
st.markdown('</div>', unsafe_allow_html=True)

# 3 Result Pie
st.markdown('<div class="glass">', unsafe_allow_html=True)
res = ipl['result'].value_counts().reset_index()
res.columns = ['Result','Count']
st.plotly_chart(px.pie(res, names='Result', values='Count', title="Match Results"))
st.markdown('</div>', unsafe_allow_html=True)

# 4 Run Rate Histogram
st.markdown('<div class="glass">', unsafe_allow_html=True)
st.plotly_chart(px.histogram(ipl, x='cur_run_rate', title="Run Rate Distribution"))
st.markdown('</div>', unsafe_allow_html=True)

# 5 Wickets vs Runs
st.markdown('<div class="glass">', unsafe_allow_html=True)
wr = ipl.groupby('wickets')['runs_left'].mean().reset_index()
st.plotly_chart(px.line(wr, x='wickets', y='runs_left', title="Runs Left vs Wickets"))
st.markdown('</div>', unsafe_allow_html=True)

# 6 Correlation Heatmap
st.markdown('<div class="glass">', unsafe_allow_html=True)
corr = ipl.select_dtypes(include='number').corr()
st.plotly_chart(px.imshow(corr, text_auto=True, title="Correlation Heatmap"))
st.markdown('</div>', unsafe_allow_html=True)

# 7 Team Wins
st.markdown('<div class="glass">', unsafe_allow_html=True)
wins = ipl[ipl['result']==1]['batting_team'].value_counts().reset_index()
wins.columns = ['Team','Wins']
st.plotly_chart(px.bar(wins, x='Team', y='Wins', title="Team Wins"))
st.markdown('</div>', unsafe_allow_html=True)

st.markdown("## 🎥 Multi-Year Animated Analysis")

team_year = filtered_year_df.groupby(
    ['year', 'batting_team']
)['runs'].sum().reset_index()

import plotly.express as px

fig = px.bar(
    team_year,
    x='batting_team',
    y='runs',
    color='batting_team',
    animation_frame='year',
    title="Runs Scored by Teams Across Years"
)

st.plotly_chart(fig, use_container_width=True)

# -------- FOOTER --------
st.markdown("---")
st.markdown("🏏 IPL Full Analytics Dashboard")

# ================= FINAL YEAR LEVEL ANALYTICS (ADDED ONLY) =================

st.markdown("## 🎓 Advanced Analytics & Interactive Insights")

# -------- INTERACTIVE FILTERS --------
st.sidebar.markdown("## 🔍 Advanced Filters")

selected_city = st.sidebar.multiselect(
    "Select City",
    options=ipl['city'].dropna().unique(),
    default=ipl['city'].dropna().unique()
)

filtered_df = ipl[ipl['city'].isin(selected_city)]

# -------- 1. MULTI-DIMENSIONAL SCATTER --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

fig = px.scatter(
    filtered_df,
    x="balls_left",
    y="runs_left",
    color="wickets",
    size="cur_run_rate",
    hover_data=["batting_team","bowling_team"],
    title="Multi-Dimensional Match Pressure Analysis"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 2. TEAM PERFORMANCE COMPARISON --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

team_perf = filtered_df.groupby('batting_team').agg({
    'runs_left':'mean',
    'cur_run_rate':'mean',
    'result':'mean'
}).reset_index()

fig = px.bar(
    team_perf,
    x='batting_team',
    y='cur_run_rate',
    color='result',
    title="Team Performance Comparison (Run Rate vs Win %)"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 3. HEATMAP: TEAM DOMINANCE --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

heatmap = pd.crosstab(filtered_df['batting_team'], filtered_df['bowling_team'])

fig = px.imshow(
    heatmap,
    text_auto=True,
    title="Team Dominance Matrix"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 4. WIN PROBABILITY TREND --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

win_trend = filtered_df.groupby('balls_left')['result'].mean().reset_index()

fig = px.area(
    win_trend,
    x='balls_left',
    y='result',
    title="Win Probability Trend During Match"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 5. CLUSTER / DENSITY ANALYSIS --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

fig = px.density_contour(
    filtered_df,
    x="cur_run_rate",
    y="req_run_rate",
    title="Run Rate Density Clustering"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 6. MATCH SITUATION SEGMENTATION (FIXED) --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

seg_df = filtered_df.copy()

# 🔧 Strong cleaning
seg_df['req_run_rate'] = pd.to_numeric(seg_df['req_run_rate'], errors='coerce')

# Remove invalid rows completely
seg_df = seg_df.dropna(subset=['req_run_rate'])

# 🚀 Vectorized classification (NO apply → NO error)
seg_df['pressure_level'] = pd.cut(
    seg_df['req_run_rate'],
    bins=[-1, 7, 10, 100],
    labels=["Low Pressure", "Medium Pressure", "High Pressure"]
)

fig = px.pie(
    seg_df,
    names='pressure_level',
    title="Match Situation Segmentation"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


# -------- 7. PARALLEL COORDINATES (ADVANCED VISUAL) --------
st.markdown('<div class="glass">', unsafe_allow_html=True)

sample_df = filtered_df[['runs_left','balls_left','wickets','cur_run_rate']].dropna().head(500)

fig = px.parallel_coordinates(
    sample_df,
    color="cur_run_rate",
    title="Multi-Factor Match Analysis"
)

st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown("### 📈 Run Progress (Ball-by-Ball)")

progress = match_df.groupby('ball_id')['total_runs'].max().reset_index()

fig = px.line(
    progress,
    x='ball_id',
    y='total_runs',
    title="Score Progression"
)

st.plotly_chart(fig, use_container_width=True)

st.markdown("### ⚡ CRR vs RRR")

rr_df = match_df.groupby('ball_id')[['cur_run_rate','req_run_rate']].mean().reset_index()

fig = px.line(
    rr_df,
    x='ball_id',
    y=['cur_run_rate','req_run_rate'],
    title="Run Rate Comparison"
)

st.plotly_chart(fig, use_container_width=True)

st.markdown("### 🎯 Wicket Timeline")

wickets = match_df[match_df['wickets'] == 1]

fig = px.scatter(
    wickets,
    x='ball_id',
    y='total_runs',
    title="Wickets Fall Moments"
)

st.plotly_chart(fig, use_container_width=True)

st.markdown("### 🔥 Momentum Shift")

match_df['rolling_runs'] = match_df['runs'].rolling(6).sum()

fig = px.area(
    match_df,
    x='ball_id',
    y='rolling_runs',
    title="Last Over Momentum"
)

st.plotly_chart(fig, use_container_width=True)