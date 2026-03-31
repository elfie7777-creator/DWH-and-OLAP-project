"""
Healthcare Data Warehouse - Interactive Dashboard 
Student ID: 002818
Module: Data Warehousing and OLAP (7BDIN014C)

The dashboard for this coursework was built using Python with the Streamlit library,
supported by Pandas for data handling and Plotly for visualisations. 
It connects to the prepared data warehouse and presents the results in an interactive format, 
allowing users to explore trends, regional differences,
and relationships between variables. Several filters such as year, region, and income group 
were implemented to support flexible analysis. 
This approach demonstrates how analytical results can be presented in a simple and accessible 
interface. The dashboard can be viewed locally at the following address: http://localhost:8501/
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import create_engine

# Page configuration
st.set_page_config(
    page_title="Healthcare Data Warehouse Dashboard",
    page_icon="🏥",
    layout="wide"
)

# Database connection
@st.cache_resource
def get_connection():
    DB_USER = "postgres"
    DB_PASS = "postgres"
    DB_HOST = "localhost"
    DB_PORT = "5432"
    DB_NAME = "healthcare_dw"
    
    connection_string = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(connection_string)

engine = get_connection()

# Load data
@st.cache_data
def load_data():
    query = """
    SELECT 
        t.year,
        c.country_code,
        c.country_name,
        c.region,
        c.income_group,
        f.expenditure_per_capita,
        f.life_expectancy,
        f.population
    FROM fact_health_metrics f
    JOIN dim_country c ON f.country_key = c.country_key
    JOIN dim_time t ON f.time_key = t.time_key
    WHERE f.expenditure_per_capita IS NOT NULL
      AND f.life_expectancy IS NOT NULL;
    """
    return pd.read_sql(query, engine)

df = load_data()

# Title and header
st.title("🏥 Healthcare Data Warehouse Dashboard")
st.markdown("### Student ID: 002818 | Module: Data Warehousing and OLAP")
st.markdown("---")

# Sidebar filters
st.sidebar.header("🔍 Filters")

# Year filter
years = sorted(df['year'].unique())
selected_years = st.sidebar.slider(
    "Select Year Range",
    min_value=int(min(years)),
    max_value=int(max(years)),
    value=(int(min(years)), int(max(years)))
)

# Region filter
regions = ['All'] + sorted(df['region'].dropna().unique().tolist())
selected_region = st.sidebar.selectbox("Select Region", regions)

# Income group filter
income_groups = ['All'] + sorted(df['income_group'].dropna().unique().tolist())
selected_income = st.sidebar.selectbox("Select Income Group", income_groups)

# Filter data
filtered_df = df[
    (df['year'] >= selected_years[0]) & 
    (df['year'] <= selected_years[1])
]

if selected_region != 'All':
    filtered_df = filtered_df[filtered_df['region'] == selected_region]

if selected_income != 'All':
    filtered_df = filtered_df[filtered_df['income_group'] == selected_income]

# Key Metrics
st.header("📊 Key Metrics")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Countries", f"{filtered_df['country_name'].nunique()}")
with col2:
    st.metric("Avg Expenditure", f"${filtered_df['expenditure_per_capita'].mean():.2f}")
with col3:
    st.metric("Avg Life Expectancy", f"{filtered_df['life_expectancy'].mean():.1f} yrs")
with col4:
    st.metric("Total Observations", f"{len(filtered_df):,}")

st.markdown("---")

# Row 1: Spending Trends and Regional Comparison
col1, col2 = st.columns(2)

with col1:
    st.subheader("📈 Spending Trends by Income Group")
    
    trend_data = filtered_df.groupby(['year', 'income_group'])['expenditure_per_capita'].mean().reset_index()
    
    fig1 = px.line(
        trend_data, 
        x='year', 
        y='expenditure_per_capita',
        color='income_group',
        labels={
            'expenditure_per_capita': 'Avg Expenditure ($)',
            'year': 'Year',
            'income_group': 'Income Group'
        },
        title="Widening Global Gap"
    )
    fig1.update_layout(height=400)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("🌍 Regional Comparison")
    
    regional_data = filtered_df.groupby('region').agg({
        'expenditure_per_capita': 'mean',
        'life_expectancy': 'mean'
    }).reset_index().sort_values('expenditure_per_capita', ascending=True)
    
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        y=regional_data['region'],
        x=regional_data['expenditure_per_capita'],
        name='Expenditure',
        orientation='h',
        marker_color='steelblue'
    ))
    
    fig2.update_layout(
        title="Average Expenditure by Region",
        xaxis_title="Expenditure ($)",
        yaxis_title="Region",
        height=400
    )
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# Row 2: Correlation Analysis
st.subheader("🔬 Correlation Analysis: Spending vs Outcomes")

# Filter for most recent year for correlation
recent_year = filtered_df['year'].max()
recent_data = filtered_df[filtered_df['year'] == recent_year]

fig3 = px.scatter(
    recent_data,
    x='expenditure_per_capita',
    y='life_expectancy',
    color='income_group',
    size='population',
    hover_data=['country_name', 'year'],
    labels={
        'expenditure_per_capita': 'Expenditure per Capita ($)',
        'life_expectancy': 'Life Expectancy (years)',
        'income_group': 'Income Group'
    },
    title=f"Spending vs Outcomes ({recent_year})"
)
fig3.update_layout(height=500)
st.plotly_chart(fig3, use_container_width=True)

# Calculate correlations
st.subheader("📉 Correlation Coefficients by Income Group")
corr_cols = st.columns(4)

for idx, income_group in enumerate(sorted(recent_data['income_group'].dropna().unique())):
    group_data = recent_data[recent_data['income_group'] == income_group]
    corr = group_data['expenditure_per_capita'].corr(group_data['life_expectancy'])
    
    with corr_cols[idx]:
        st.metric(
            income_group,
            f"r = {corr:.4f}",
            delta=f"n = {len(group_data)}"
        )

st.markdown("---")

# Row 3: Geographic Distribution
st.subheader("🗺️ Geographic Distribution")

col1, col2 = st.columns([2, 1])

with col1:
    # Map visualization
    map_data = filtered_df[filtered_df['year'] == recent_year].copy()
    
    fig4 = px.choropleth(
        map_data,
        locations='country_code',
        color='expenditure_per_capita',
        hover_name='country_name',
        hover_data={
            'country_code': False,
            'expenditure_per_capita': ':.2f',
            'life_expectancy': ':.2f'
        },
        color_continuous_scale='RdYlGn',
        labels={'expenditure_per_capita': 'Expenditure ($)'},
        title=f"Global Healthcare Expenditure Map ({recent_year})"
    )
    fig4.update_layout(height=500)
    st.plotly_chart(fig4, use_container_width=True)

with col2:
    st.subheader("🔝 Top 10 Spenders")
    top10 = filtered_df[filtered_df['year'] == recent_year].nlargest(10, 'expenditure_per_capita')[
        ['country_name', 'expenditure_per_capita', 'life_expectancy']
    ]
    top10.columns = ['Country', 'Expenditure ($)', 'Life Exp (yrs)']
    st.dataframe(top10, hide_index=True, use_container_width=True)

st.markdown("---")

# Data Explorer
with st.expander("📋 View Raw Data"):
    st.dataframe(
        filtered_df[['year', 'country_name', 'region', 'income_group', 
                    'expenditure_per_capita', 'life_expectancy', 'population']],
        use_container_width=True
    )
    
    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Filtered Data as CSV",
        data=csv,
        file_name=f"healthcare_data_{selected_years[0]}_{selected_years[1]}.csv",
        mime="text/csv"
    )

# Footer
st.markdown("---")
st.markdown("""
**Key Findings:**
- 🔴 North America spends 10× more than East Asia but achieves only 11.5% better life expectancy
- 🔴 Global spending gap widened from 67-fold (2000) to 81-fold (2019)
- 🔴 Correlation: r=0.54 (high-income) vs r=0.18 (low-income)
""")

st.markdown("*Healthcare Data Warehouse Dashboard | Student 002818 | 7BDIN014C*")
