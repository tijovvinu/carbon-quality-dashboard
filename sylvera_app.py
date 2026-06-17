import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

st.set_page_config(
    page_title="Carbon Registry Quality Dashboard",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0e1117; }
    .metric-card {
        background: #1a1f2e;
        border: 1px solid #2d3748;
        border-radius: 8px;
        padding: 1rem 1.5rem;
        text-align: center;
    }
    .metric-value { font-size: 2rem; font-weight: 700; color: #48bb78; }
    .metric-label { font-size: 0.85rem; color: #a0aec0; margin-top: 0.25rem; }
    .flag-high { color: #fc8181; font-weight: 600; }
    .flag-med  { color: #f6ad55; font-weight: 600; }
    .flag-low  { color: #68d391; font-weight: 600; }
    h1, h2, h3 { color: #e2e8f0 !important; }
    .stTabs [data-baseweb="tab"] { color: #a0aec0; }
    .stTabs [aria-selected="true"] { color: #48bb78 !important; }
    .sidebar-section { color: #a0aec0; font-size: 0.8rem; margin-bottom: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ── Data loading ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data(path):
    core_cols = {
        'Project ID': 'project_id',
        'Project Name': 'project_name',
        'Voluntary Registry': 'registry',
        'Voluntary Status': 'status',
        'Scope': 'scope',
        'Type': 'project_type',
        'Reduction / Removal': 'reduction_removal',
        'Methodology / Protocol': 'methodology',
        'Methodology Version': 'methodology_version',
        'Region': 'region',
        'Country': 'country',
        'State': 'state',
        'Project Site Location': 'site_location',
        'Project Developer': 'developer',
        'Total Credits \nIssued': 'total_issued',
        'Total Credits \nRetired': 'total_retired',
        'Total Credits Remaining': 'total_remaining',
        'Total Buffer \nPool Deposits': 'buffer_pool',
        'Reversals Not Covered by Buffer': 'uncovered_reversals',
        'First Year of Project (Vintage)': 'first_vintage',
        'Project Listed': 'date_listed',
        'Project Registered \n': 'date_registered',
        'Estimated Annual Emission Reductions': 'estimated_annual_reductions',
        'Project Description': 'project_description',
    }
    df = pd.read_excel(path, sheet_name='PROJECTS', header=3)
    df = df.rename(columns=core_cols)
    df = df[[c for c in core_cols.values() if c in df.columns]]
    df = df[df['project_id'].notna()].copy()

    # Numeric
    for col in ['total_issued', 'total_retired', 'total_remaining',
                'buffer_pool', 'uncovered_reversals', 'estimated_annual_reductions']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    df['first_vintage'] = pd.to_numeric(df['first_vintage'], errors='coerce')

    # Retirement ratio
    df['retirement_ratio'] = np.where(
        df['total_issued'] > 0,
        df['total_retired'] / df['total_issued'],
        0
    )

    # ── Completeness score ────────────────────────────────────────────────────
    # 8 key fields a quality analyst would check
    quality_fields = {
        'methodology': 'Methodology',
        'methodology_version': 'Methodology Version',
        'site_location': 'Site Location',
        'developer': 'Developer',
        'first_vintage': 'First Vintage Year',
        'estimated_annual_reductions': 'Estimated Annual Reductions',
        'project_description': 'Project Description',
        'date_registered': 'Registration Date',
    }
    df['completeness_score'] = 0
    for field in quality_fields:
        if field in df.columns:
            df['completeness_score'] += df[field].notna().astype(int)
    df['completeness_pct'] = (df['completeness_score'] / len(quality_fields) * 100).round(1)

    def grade(pct):
        if pct >= 87.5: return 'High'
        if pct >= 62.5: return 'Medium'
        return 'Low'
    df['completeness_grade'] = df['completeness_pct'].apply(grade)

    # ── Risk flags ────────────────────────────────────────────────────────────
    flags = []
    for _, r in df.iterrows():
        f = []
        if r['total_issued'] > 1_000_000 and r['retirement_ratio'] < 0.01:
            f.append('High issuance, near-zero retirement')
        if r['uncovered_reversals'] > 0:
            f.append('Uncovered reversals')
        if r.get('status') == 'Canceled' and r['total_remaining'] > 0:
            f.append('Canceled with credits outstanding')
        if r.get('status') == 'Listed' and r['total_issued'] == 0:
            f.append('Listed but no credits issued')
        flags.append('; '.join(f) if f else '')
    df['risk_flags'] = flags
    df['has_flags'] = df['risk_flags'] != ''

    return df, list(quality_fields.values())

# ── Load ──────────────────────────────────────────────────────────────────────
try:
    df, quality_field_labels = load_data('/mnt/user-data/uploads/Voluntary-Registry-Offsets-Database--v2026-02.xlsx')
except Exception as e:
    st.error(f"Could not load data: {e}")
    st.stop()

# ── Sidebar filters ───────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/5/55/Emblem-leaf.svg/200px-Emblem-leaf.svg.png", width=50)
    st.title("🌿 Filters")

    registries = ['All'] + sorted(df['registry'].dropna().unique().tolist())
    sel_registry = st.selectbox("Registry", registries)

    scopes = ['All'] + sorted(df['scope'].dropna().unique().tolist())
    sel_scope = st.selectbox("Scope", scopes)

    statuses = ['All'] + sorted(df['status'].dropna().unique().tolist())
    sel_status = st.selectbox("Status", statuses)

    grades = ['All', 'High', 'Medium', 'Low']
    sel_grade = st.selectbox("Completeness Grade", grades)

    show_flagged = st.checkbox("Show flagged projects only", value=False)

    st.markdown("---")
    st.markdown('<p class="sidebar-section">Data: Berkeley Carbon Trading Project (v2026-02)<br>Licence: CC BY 4.0</p>', unsafe_allow_html=True)

# ── Apply filters ─────────────────────────────────────────────────────────────
fdf = df.copy()
if sel_registry != 'All': fdf = fdf[fdf['registry'] == sel_registry]
if sel_scope    != 'All': fdf = fdf[fdf['scope']    == sel_scope]
if sel_status   != 'All': fdf = fdf[fdf['status']   == sel_status]
if sel_grade    != 'All': fdf = fdf[fdf['completeness_grade'] == sel_grade]
if show_flagged:          fdf = fdf[fdf['has_flags']]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🌿 Carbon Registry Quality Dashboard")
st.caption("Analysing data quality, issuance trends, and risk signals across 11,110+ voluntary carbon offset projects · Built with Berkeley VROD · Inspired by Sylvera's due-diligence methodology")
st.markdown("---")

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(f'<div class="metric-card"><div class="metric-value">{len(fdf):,}</div><div class="metric-label">Projects</div></div>', unsafe_allow_html=True)
with k2:
    issued = fdf['total_issued'].sum()
    st.markdown(f'<div class="metric-card"><div class="metric-value">{issued/1e9:.2f}B</div><div class="metric-label">Credits Issued</div></div>', unsafe_allow_html=True)
with k3:
    retired = fdf['total_retired'].sum()
    ret_rate = retired/issued*100 if issued > 0 else 0
    st.markdown(f'<div class="metric-card"><div class="metric-value">{ret_rate:.1f}%</div><div class="metric-label">Retirement Rate</div></div>', unsafe_allow_html=True)
with k4:
    flagged = fdf['has_flags'].sum()
    st.markdown(f'<div class="metric-card"><div class="metric-value">{flagged:,}</div><div class="metric-label">Flagged Projects</div></div>', unsafe_allow_html=True)
with k5:
    avg_comp = fdf['completeness_pct'].mean()
    st.markdown(f'<div class="metric-card"><div class="metric-value">{avg_comp:.0f}%</div><div class="metric-label">Avg Completeness</div></div>', unsafe_allow_html=True)

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📊 Market Overview", "🔍 Data Quality", "⚠️ Risk Flags", "🔎 Project Explorer"])

# ════ TAB 1: Market Overview ══════════════════════════════════════════════════
with tab1:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Projects by Scope")
        scope_df = fdf.groupby('scope').agg(
            projects=('project_id', 'count'),
            issued=('total_issued', 'sum')
        ).reset_index().sort_values('projects', ascending=True)
        fig = px.bar(scope_df, x='projects', y='scope', orientation='h',
                     color='issued', color_continuous_scale='Greens',
                     labels={'projects': 'Number of Projects', 'scope': '', 'issued': 'Credits Issued'},
                     template='plotly_dark')
        fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0),
                          coloraxis_colorbar=dict(title="Credits<br>Issued"))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Credits Issued vs Retired by Registry")
        reg_df = fdf.groupby('registry').agg(
            issued=('total_issued', 'sum'),
            retired=('total_retired', 'sum')
        ).reset_index()
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(name='Issued', x=reg_df['registry'], y=reg_df['issued'],
                              marker_color='#48bb78'))
        fig2.add_trace(go.Bar(name='Retired', x=reg_df['registry'], y=reg_df['retired'],
                              marker_color='#276749'))
        fig2.update_layout(barmode='group', template='plotly_dark', height=380,
                           margin=dict(l=0, r=0, t=10, b=0),
                           legend=dict(orientation='h', yanchor='bottom', y=1.02))
        st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Project Status Distribution")
        status_df = fdf['status'].value_counts().reset_index()
        status_df.columns = ['status', 'count']
        status_df = status_df.sort_values('count', ascending=True)
        fig3 = px.bar(status_df, x='count', y='status', orientation='h',
                      color='count', color_continuous_scale='Greens',
                      template='plotly_dark',
                      labels={'count': 'Number of Projects', 'status': ''})
        fig3.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0),
                           coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("Top 10 Countries by Credits Issued")
        country_df = fdf.groupby('country')['total_issued'].sum().nlargest(10).reset_index()
        fig4 = px.bar(country_df, x='total_issued', y='country', orientation='h',
                      color='total_issued', color_continuous_scale='Greens',
                      template='plotly_dark',
                      labels={'total_issued': 'Credits Issued', 'country': ''})
        fig4.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0),
                           showlegend=False, coloraxis_showscale=False)
        st.plotly_chart(fig4, use_container_width=True)

    # Retirement ratio distribution
    st.subheader("Retirement Ratio Distribution")
    st.caption("A low retirement ratio means most credits issued have never been used — a key quality signal.")
    ret_df = fdf[fdf['total_issued'] > 0].copy()
    ret_df['ratio_bucket'] = pd.cut(ret_df['retirement_ratio'],
                                     bins=[0, 0.01, 0.1, 0.25, 0.5, 0.75, 1.0, float('inf')],
                                     labels=['<1%', '1-10%', '10-25%', '25-50%', '50-75%', '75-100%', '>100%'])
    bucket_df = ret_df['ratio_bucket'].value_counts().sort_index().reset_index()
    bucket_df.columns = ['ratio_bucket', 'count']
    fig5 = px.bar(bucket_df, x='ratio_bucket', y='count',
                  color='count', color_continuous_scale='RdYlGn',
                  template='plotly_dark',
                  labels={'ratio_bucket': 'Retirement Ratio', 'count': 'Projects'})
    fig5.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0),
                       coloraxis_showscale=False)
    st.plotly_chart(fig5, use_container_width=True)

# ════ TAB 2: Data Quality ═════════════════════════════════════════════════════
with tab2:
    st.subheader("Data Completeness Analysis")
    st.caption("Each project is scored across 8 key fields that a carbon analyst would verify during due diligence.")

    col1, col2 = st.columns(2)

    with col1:
        grade_counts = fdf['completeness_grade'].value_counts().reset_index()
        grade_counts.columns = ['grade', 'count']
        grade_order = {'High': 0, 'Medium': 1, 'Low': 2}
        grade_counts['order'] = grade_counts['grade'].map(grade_order)
        grade_counts = grade_counts.sort_values('order')
        colour_map = {'High': '#48bb78', 'Medium': '#f6ad55', 'Low': '#fc8181'}
        fig6 = px.pie(grade_counts, values='count', names='grade',
                      color='grade', color_discrete_map=colour_map,
                      template='plotly_dark', hole=0.45,
                      title='Completeness Grade Distribution')
        fig6.update_layout(height=340, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig6, use_container_width=True)

    with col2:
        # Field-level completeness
        field_completeness = []
        field_map = {
            'methodology': 'Methodology',
            'methodology_version': 'Methodology Version',
            'site_location': 'Site Location',
            'developer': 'Developer',
            'first_vintage': 'First Vintage Year',
            'estimated_annual_reductions': 'Est. Annual Reductions',
            'project_description': 'Project Description',
            'date_registered': 'Registration Date',
        }
        for field, label in field_map.items():
            if field in fdf.columns:
                pct = fdf[field].notna().mean() * 100
                field_completeness.append({'Field': label, 'Completeness %': round(pct, 1)})
        fc_df = pd.DataFrame(field_completeness).sort_values('Completeness %')
        fig7 = px.bar(fc_df, x='Completeness %', y='Field', orientation='h',
                      color='Completeness %',
                      color_continuous_scale=['#fc8181', '#f6ad55', '#48bb78'],
                      range_color=[0, 100],
                      template='plotly_dark',
                      title='Field-Level Completeness')
        fig7.update_layout(height=340, margin=dict(l=0, r=0, t=40, b=0),
                           coloraxis_showscale=False)
        st.plotly_chart(fig7, use_container_width=True)

    # Completeness by registry
    st.subheader("Average Completeness by Registry")
    reg_comp = fdf.groupby('registry')['completeness_pct'].mean().reset_index()
    reg_comp.columns = ['Registry', 'Avg Completeness %']
    fig8 = px.bar(reg_comp.sort_values('Avg Completeness %'),
                  x='Avg Completeness %', y='Registry', orientation='h',
                  color='Avg Completeness %',
                  color_continuous_scale=['#fc8181', '#f6ad55', '#48bb78'],
                  range_color=[0, 100],
                  template='plotly_dark')
    fig8.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0),
                       coloraxis_showscale=False)
    st.plotly_chart(fig8, use_container_width=True)

    # Low completeness table
    st.subheader("Projects with Low Completeness (Score < 50%)")
    low_df = fdf[fdf['completeness_pct'] < 50][
        ['project_id', 'project_name', 'registry', 'scope', 'status',
         'completeness_pct', 'total_issued']
    ].sort_values('total_issued', ascending=False).head(50)
    low_df.columns = ['ID', 'Project Name', 'Registry', 'Scope', 'Status',
                       'Completeness %', 'Credits Issued']
    low_df['Credits Issued'] = low_df['Credits Issued'].apply(lambda x: f"{x:,.0f}")
    st.dataframe(low_df, use_container_width=True, height=300)

# ════ TAB 3: Risk Flags ═══════════════════════════════════════════════════════
with tab3:
    st.subheader("Risk Flag Analysis")
    st.caption("""
    Four risk patterns are flagged — each represents a signal that a carbon analyst at Sylvera would investigate:
    - **High issuance, near-zero retirement** — credits aren't being used, possible quality/credibility issue
    - **Uncovered reversals** — emission reductions were reversed and not covered by the buffer pool
    - **Canceled with credits outstanding** — project canceled but credits still in circulation
    - **Listed but no credits issued** — project registered but no verified reductions produced
    """)

    col1, col2 = st.columns(2)
    with col1:
        total_flagged = fdf['has_flags'].sum()
        flag_pct = total_flagged / len(fdf) * 100 if len(fdf) > 0 else 0
        st.metric("Flagged Projects", f"{total_flagged:,}", f"{flag_pct:.1f}% of filtered set")

    with col2:
        clean = len(fdf) - total_flagged
        st.metric("Clean Projects", f"{clean:,}", f"{100-flag_pct:.1f}% of filtered set")

    # Flag breakdown
    flag_types = {
        'High issuance, near-zero retirement': 0,
        'Uncovered reversals': 0,
        'Canceled with credits outstanding': 0,
        'Listed but no credits issued': 0,
    }
    for flags_str in fdf[fdf['has_flags']]['risk_flags']:
        for ft in flag_types:
            if ft in flags_str:
                flag_types[ft] += 1

    ft_df = pd.DataFrame(list(flag_types.items()), columns=['Flag Type', 'Count'])
    fig9 = px.bar(ft_df.sort_values('Count'), x='Count', y='Flag Type',
                  orientation='h', color='Count',
                  color_continuous_scale=['#48bb78', '#f6ad55', '#fc8181'],
                  template='plotly_dark')
    fig9.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0),
                       coloraxis_showscale=False)
    st.plotly_chart(fig9, use_container_width=True)

    st.subheader("Flagged Projects")
    flagged_df = fdf[fdf['has_flags']][
        ['project_id', 'project_name', 'registry', 'scope', 'status',
         'total_issued', 'total_retired', 'retirement_ratio', 'risk_flags']
    ].sort_values('total_issued', ascending=False)

    flagged_df['total_issued'] = flagged_df['total_issued'].apply(lambda x: f"{x:,.0f}")
    flagged_df['total_retired'] = flagged_df['total_retired'].apply(lambda x: f"{x:,.0f}")
    flagged_df['retirement_ratio'] = flagged_df['retirement_ratio'].apply(lambda x: f"{x:.1%}")
    flagged_df.columns = ['ID', 'Project Name', 'Registry', 'Scope', 'Status',
                           'Credits Issued', 'Credits Retired', 'Ret. Ratio', 'Risk Flags']
    st.dataframe(flagged_df, use_container_width=True, height=400)

    # Download flagged
    csv = flagged_df.to_csv(index=False).encode('utf-8')
    st.download_button("⬇️ Download Flagged Projects CSV", csv,
                       "flagged_projects.csv", "text/csv")

# ════ TAB 4: Project Explorer ════════════════════════════════════════════════
with tab4:
    st.subheader("Project Explorer")
    st.caption("Search and explore individual projects. Click column headers to sort.")

    search = st.text_input("Search by project name or ID", "")
    explore_df = fdf.copy()
    if search:
        mask = (
            explore_df['project_name'].str.contains(search, case=False, na=False) |
            explore_df['project_id'].str.contains(search, case=False, na=False)
        )
        explore_df = explore_df[mask]

    display_df = explore_df[[
        'project_id', 'project_name', 'registry', 'scope', 'project_type',
        'country', 'status', 'total_issued', 'total_retired',
        'retirement_ratio', 'completeness_pct', 'completeness_grade', 'risk_flags'
    ]].copy()

    display_df['total_issued'] = display_df['total_issued'].apply(lambda x: f"{x:,.0f}")
    display_df['total_retired'] = display_df['total_retired'].apply(lambda x: f"{x:,.0f}")
    display_df['retirement_ratio'] = display_df['retirement_ratio'].apply(lambda x: f"{x:.1%}")
    display_df['completeness_pct'] = display_df['completeness_pct'].apply(lambda x: f"{x:.0f}%")

    display_df.columns = ['ID', 'Project Name', 'Registry', 'Scope', 'Type',
                           'Country', 'Status', 'Issued', 'Retired',
                           'Ret. Ratio', 'Completeness', 'Grade', 'Risk Flags']

    st.dataframe(display_df, use_container_width=True, height=500)
    st.caption(f"Showing {len(display_df):,} projects")

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("Built by Tijo Vinu · Data: Berkeley Carbon Trading Project (CC BY 4.0) · Methodology inspired by Sylvera's carbon credit quality framework")
