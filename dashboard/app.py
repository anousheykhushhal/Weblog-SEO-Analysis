"""dashboard/app.py

Interactive 7-page SEO & Web Server Log Analytics Dashboard for Group 13.
Run from repository root:
    streamlit run dashboard/app.py
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "data"
FIGURES_DIR = Path(__file__).resolve().parent.parent / "outputs" / "figures"

st.set_page_config(
    page_title="Web Server Log SEO Dashboard | Group 13",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_csv(name: str, **kwargs) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        st.error(
            f"Missing data file: `{path}`. Run `python scripts/make_dummy_dashboard_data.py` "
            "or copy aggregated tables from `outputs/tables/` into `dashboard/data/`."
        )
        st.stop()
    return pd.read_csv(path, **kwargs)


# Load core tables
daily = load_csv("daily_traffic", parse_dates=["date"])
session_kpis = load_csv("session_kpis")
status_df = load_csv("status_summary")
top404 = load_csv("top_404")
redirects_5xx = load_csv("redirects_and_5xx")
heavy_pages = load_csv("heavy_pages")
bots = load_csv("bot_summary")
disguised_bots = load_csv("disguised_bots")
heatmap_df = load_csv("hourly_heatmap")
referrers = load_csv("referrers")
search_landing = load_csv("search_landing_pages")
entry_exit = load_csv("entry_exit_pages")
transitions = load_csv("top_transitions")
bot_metrics = load_csv("bot_model_metrics")
feat_imp = load_csv("feature_importance_bot")
page_clusters = load_csv("page_clusters")
error_metrics = load_csv("error_model_metrics")
actions = load_csv("seo_action_list")

# Sidebar navigation & global filters
st.sidebar.title("Weblog SEO Analytics")
st.sidebar.caption("Big Data Analytics (404) — Group 13")

pages = [
    "Overview",
    "Site health",
    "Bots & crawlers",
    "Traffic & audience",
    "Navigation",
    "ML insights",
    "Recommendations",
]
page = st.sidebar.radio("Navigate", pages)

st.sidebar.divider()
st.sidebar.subheader("Global Filters")

min_date = daily["date"].min().date()
max_date = daily["date"].max().date()
date_range = st.sidebar.date_input(
    "Date range (Overview)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    d0, d1 = date_range
else:
    d0, d1 = min_date, max_date

traffic_filter = st.sidebar.selectbox(
    "Traffic segment",
    options=["All", "Human", "Bot"],
    index=0,
)

status_filter = st.sidebar.selectbox(
    "HTTP status class (Site health)",
    options=["All", "2xx", "3xx", "4xx", "5xx"],
    index=0,
)

# Filtered daily view
view_daily = daily[
    (daily["date"] >= pd.Timestamp(d0)) & (daily["date"] <= pd.Timestamp(d1))
].copy()
if view_daily.empty:
    view_daily = daily.copy()


# ==============================================================================
# PAGE 1: OVERVIEW
# ==============================================================================
if page == "Overview":
    st.title("Web Server Log Analysis for SEO — Group 13")
    st.caption(
        "Descriptive, predictive, and prescriptive insights across visitor and search-crawler traffic."
    )

    total_req = int(view_daily["requests"].sum())
    human_req = int(view_daily["human_requests"].sum())
    bot_req = int(view_daily["bot_requests"].sum())
    total_errors = int(view_daily["errors_4xx"].sum() + view_daily["errors_5xx"].sum())

    if traffic_filter == "Human":
        shown_req = human_req
    elif traffic_filter == "Bot":
        shown_req = bot_req
    else:
        shown_req = total_req

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Requests ({traffic_filter})", f"{shown_req:,}")
    c2.metric("Overall Error Rate (4xx + 5xx)", f"{(total_errors / max(total_req, 1)):.1%}")
    c3.metric("Bot Traffic Share", f"{(bot_req / max(total_req, 1)):.1%}")
    c4.metric("Avg Unique IPs / Day", f"{view_daily['unique_ips'].mean():,.0f}")

    # Secondary session KPIs row
    # session_kpis.csv is stored as two columns: metric, value
    sk = dict(zip(session_kpis["metric"], session_kpis["value"]))
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total Sessions", f"{int(sk['sessions']):,}")
    s2.metric("Median Pages / Session", f"{sk['median_pages_per_session']:.0f}")
    s3.metric("Median Session Duration", f"{sk['median_duration_min']:.1f} min")
    s4.metric("Bounce Rate", f"{sk['bounce_rate_pct']:.1f}%")

    y_cols = (
        ["human_requests", "bot_requests"]
        if traffic_filter == "All"
        else (["human_requests"] if traffic_filter == "Human" else ["bot_requests"])
    )
    fig_daily = px.line(
        view_daily,
        x="date",
        y=y_cols,
        markers=True,
        title="Daily Server Requests: Human Visitors vs. Automated Bots",
        labels={"value": "Requests", "date": "Date", "variable": "Traffic Type"},
    )
    st.plotly_chart(fig_daily, width="stretch")

    st.subheader("Headline Findings")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.success(
            f"**Organic Search Strength:** Search engines drive the largest share of "
            f"high-intent human sessions across `/product` and `/category` landing pages."
        )
    with col_b:
        st.warning(
            f"**Crawler Budget Leakage:** Automated bots account for "
            f"{(bot_req / max(total_req, 1)):.1%} of all server hits, spending heavy crawl "
            "capacity on parameterized `/filter/*` URLs."
        )
    with col_c:
        st.error(
            f"**Recoverable 404 Losses:** High-volume broken product links from external "
            "search referrals are dropping qualified human visitors."
        )

    st.info(
        "**What this means:** Nearly one-third of server capacity serves automated bots while "
        "broken product links and filter URLs dilute both user experience and search-engine crawl efficiency."
    )


# ==============================================================================
# PAGE 2: SITE HEALTH
# ==============================================================================
elif page == "Site health":
    st.title("Site Health: HTTP Status Codes, Broken Links & Heavy Pages")

    filt_status = status_df.copy()
    # status_summary.csv has no human/bot split, so the segment filter only applies when that column exists
    if traffic_filter != "All" and "traffic_type" in filt_status.columns:
        filt_status = filt_status[filt_status["traffic_type"] == traffic_filter]
    if status_filter != "All":
        filt_status = filt_status[filt_status["status_class"] == status_filter]

    left, right = st.columns([1, 1])
    with left:
        grouped_class = (
            filt_status.groupby("status_class", as_index=False)["requests"].sum()
        )
        fig_status = px.bar(
            grouped_class,
            x="status_class",
            y="requests",
            color="status_class",
            title=f"Requests by HTTP Status Class ({traffic_filter})",
            labels={"status_class": "Status Class", "requests": "Requests"},
        )
        st.plotly_chart(fig_status, width="stretch")

    with right:
        hide_scans = st.checkbox("Hide automated security scans (/wp-login.php, /.env)", value=True)
        shown_404 = top404[~top404["is_scan"]].copy() if hide_scans else top404.copy()
        fig_404 = px.bar(
            shown_404.head(10),
            x="hits",
            y="path_decoded",
            orientation="h",
            color="top_referrer_type",
            title="Top Broken URLs (HTTP 404) by Referrer Source",
            labels={"hits": "404 Hits", "path_decoded": "Requested Path", "top_referrer_type": "Referrer"},
        )
        fig_404.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_404, width="stretch")

    st.subheader("Top Broken Links (404) Details")
    st.dataframe(shown_404, width="stretch")

    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Redirects (3xx) & Server Errors (5xx)")
        st.dataframe(redirects_5xx, width="stretch")
    with c_right:
        st.subheader("Heaviest Pages & Assets (Bandwidth Bottlenecks)")
        st.dataframe(heavy_pages, width="stretch")

    st.info(
        "**What this means:** Implementing 301 redirects on top search-referred 404 product URLs "
        "and fixing internal broken filter links will immediately recover lost organic traffic."
    )


# ==============================================================================
# PAGE 3: BOTS & CRAWLERS
# ==============================================================================
elif page == "Bots & crawlers":
    st.title("Bots, Search Crawlers & Disguised Scrapers")

    bots = bots.copy()
    # share of a crawler's requests that went to query-string URLs, static files or 404s
    # (the three groups can overlap a little, so this is an approximate upper figure)
    bots["pct_query_or_static"] = (
        bots["pct_with_query"] + bots["pct_static"] + bots["pct_404"]
    ).clip(upper=100) / 100
    bots["pct_404"] = bots["pct_404"] / 100
    total_bot_hits = int(bots.loc[bots["bot_name"] != "Human", "requests"].sum())
    googlebot_row = bots[bots["bot_name"] == "Googlebot"].iloc[0]
    disguised_hits = int(disguised_bots["n_requests"].sum())

    b1, b2, b3 = st.columns(3)
    b1.metric("Known Crawler Requests", f"{total_bot_hits:,}")
    b2.metric(
        "Googlebot Crawl-Budget Waste",
        f"{googlebot_row['pct_query_or_static']:.1%}",
        help="Share of Googlebot hits spent on query parameters, static assets, or 404s",
    )
    b3.metric("Disguised Bot Requests (Prob > 0.80)", f"{disguised_hits:,}")

    col1, col2 = st.columns(2)
    with col1:
        fig_bots = px.bar(
            bots[bots["bot_name"] != "Human"].sort_values("requests", ascending=True),
            x="requests",
            y="bot_name",
            orientation="h",
            color="pct_404",
            color_continuous_scale="Reds",
            title="Requests by Crawler (Color = 404 Error Share)",
            labels={"requests": "Requests", "bot_name": "Crawler", "pct_404": "404 Share"},
        )
        st.plotly_chart(fig_bots, width="stretch")

    with col2:
        fig_waste = px.bar(
            bots[bots["bot_name"] != "Human"],
            x="bot_name",
            y=["pct_query_or_static", "pct_404"],
            barmode="group",
            title="Crawl-Budget Waste: Query/Static Share vs. 404 Share",
            labels={"value": "Share of Bot Requests", "bot_name": "Crawler", "variable": "Waste Type"},
        )
        st.plotly_chart(fig_waste, width="stretch")

    st.subheader("Disguised Bots Detected by Behavioral ML Model (Probability > 0.80)")
    st.caption(
        "These IPs claimed standard desktop/mobile browser User-Agents but exhibited automated "
        "request velocity, /robots.txt probing, and missing referrers."
    )
    st.dataframe(disguised_bots, width="stretch")

    st.info(
        "**What this means:** Over a quarter of Googlebot visits are wasted on parameterized filter URLs, "
        "while high-velocity disguised scrapers inflate human traffic metrics unless rate-limited."
    )


# ==============================================================================
# PAGE 4: TRAFFIC & AUDIENCE
# ==============================================================================
elif page == "Traffic & audience":
    st.title("Traffic Patterns, Acquisition Referrers & Search Landing Pages")

    # hourly_heatmap.csv has one row per date and hour (all traffic together)
    heat = heatmap_df.copy()
    heat["day"] = pd.to_datetime(heat["date"]).dt.strftime("%a %d %b")
    piv = (
        heat.pivot_table(index="day", columns="hour", values="requests", aggfunc="sum")
        .reindex(
            heat.sort_values("date")["day"].drop_duplicates().tolist()
        )
        .fillna(0)
    )

    fig_heat = px.imshow(
        piv,
        aspect="auto",
        color_continuous_scale="Blues",
        title="Hourly Traffic Heatmap by Day (all traffic)",
        labels={"x": "Hour of Day (0–23)", "y": "Day", "color": "Requests"},
    )
    st.plotly_chart(fig_heat, width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        ref_view = referrers.copy()
        if traffic_filter != "All" and "traffic_type" in ref_view.columns:
            ref_view = ref_view[ref_view["traffic_type"] == traffic_filter]
        fig_ref = px.bar(
            ref_view,
            x="referrer_type",
            y="requests",
            color="referrer_domain",
            title=f"Traffic Acquisition by Referrer Channel ({traffic_filter})",
            labels={"referrer_type": "Channel", "requests": "Requests", "referrer_domain": "Domain"},
        )
        st.plotly_chart(fig_ref, width="stretch")

    with c2:
        st.subheader("Top Organic Search Landing Pages")
        st.dataframe(search_landing, width="stretch")

    st.info(
        "**What this means:** Human shopping traffic peaks between 12:00 and 20:00 on weekdays "
        "via Google search and direct visits, pinpointing late night/early morning as ideal maintenance windows."
    )


# ==============================================================================
# PAGE 5: NAVIGATION
# ==============================================================================
elif page == "Navigation":
    st.title("Visitor Journey, Entry/Exit Funnels & Navigation Transitions")

    # top_transitions.csv columns: from_page, to_page, count (drop pages that link to themselves)
    trans = transitions[transitions["from_page"] != transitions["to_page"]].copy()
    nodes = sorted(set(trans["from_page"]).union(set(trans["to_page"])))
    node_idx = {name: i for i, name in enumerate(nodes)}

    fig_sankey = go.Figure(
        data=[
            go.Sankey(
                node=dict(
                    pad=18,
                    thickness=20,
                    line=dict(color="black", width=0.5),
                    label=nodes,
                ),
                link=dict(
                    source=[node_idx[s] for s in trans["from_page"]],
                    target=[node_idx[t] for t in trans["to_page"]],
                    value=trans["count"].tolist(),
                ),
            )
        ]
    )
    fig_sankey.update_layout(
        title_text="Top Page-to-Page Navigation Flows (Sankey Diagram)",
        height=450,
    )
    st.plotly_chart(fig_sankey, width="stretch")

    st.subheader("Top Entry & Exit Pages")
    st.dataframe(entry_exit, width="stretch")

    st.info(
        "**What this means:** Most organic visitors land directly on product or category pages "
        "rather than the homepage, making clear product-to-cart funnels and category breadcrumbs essential."
    )


# ==============================================================================
# PAGE 6: ML INSIGHTS
# ==============================================================================
elif page == "ML insights":
    st.title("Machine Learning Insights: Bot Classification & URL Clustering")

    tab1, tab2, tab3 = st.tabs([
        "1. Bot-vs-Human Classifier",
        "2. K-Means URL Template Clustering",
        "3. Error-Request Model",
    ])

    with tab1:
        st.subheader("Model Performance Comparison (Behavioral IP Features Only)")
        st.caption(
            "Trained with leak-free behavioral features (`req_per_hour`, `hit_robots`, `pct_empty_ref`, "
            "`unique_url_ratio`, `pct_404`) using StandardScaler inside a Pipeline and balanced class weights."
        )
        st.dataframe(bot_metrics, width="stretch")

        col_imp1, col_imp2 = st.columns(2)
        with col_imp1:
            fig_imp = px.bar(
                feat_imp.sort_values("importance", ascending=True),
                x="importance",
                y="feature",
                orientation="h",
                title="Random Forest Feature Importances",
                labels={"importance": "Gini Importance", "feature": "IP Behavioral Feature"},
            )
            st.plotly_chart(fig_imp, width="stretch")

        with col_imp2:
            fig_coef = px.bar(
                feat_imp.sort_values("lr_coefficient", ascending=True),
                x="lr_coefficient",
                y="feature",
                orientation="h",
                title="Logistic Regression Log-Odds Coefficients",
                labels={"lr_coefficient": "Coefficient", "feature": "IP Behavioral Feature"},
            )
            st.plotly_chart(fig_coef, width="stretch")

        # Display diagnostic figures if exported by Notebook 04
        fig_files = [
            ("Confusion Matrix", FIGURES_DIR / "model_bot_confusion.png"),
            ("ROC Curve", FIGURES_DIR / "model_bot_roc.png"),
            ("Feature Importance", FIGURES_DIR / "model_bot_importance.png"),
        ]
        existing_figs = [(title, p) for title, p in fig_files if p.exists()]
        if existing_figs:
            st.subheader("Diagnostic Evaluation Plots")
            cols = st.columns(len(existing_figs))
            for col, (title, path) in zip(cols, existing_figs):
                col.image(str(path), caption=title, width="stretch")
        else:
            st.caption(
                "Note: Diagnostic PNGs (`model_bot_confusion.png`, `model_bot_roc.png`) will appear "
                "automatically once Notebook 04 exports them into `outputs/figures/`."
            )

    with tab2:
        st.subheader("K-Means Page Template Clusters (2D PCA Projection)")
        fig_pca = px.scatter(
            page_clusters,
            x="pca_1",
            y="pca_2",
            color="cluster_name",
            size="hits",
            hover_name="path_decoded",
            hover_data=["hits", "bot_share", "error_rate", "search_share", "avg_bytes"],
            title="URL Templates Clustered by Traffic, Bot Share, Errors & Page Weight",
            labels={"pca_1": "Principal Component 1", "pca_2": "Principal Component 2", "cluster_name": "Cluster"},
        )
        st.plotly_chart(fig_pca, width="stretch")
        st.dataframe(page_clusters, width="stretch")

    with tab3:
        st.subheader("HTTP Error-Request Prediction Model (Anoushey)")
        st.dataframe(error_metrics, width="stretch")

    st.info(
        "**What this means:** Behavioral IP features separate bots from humans with >0.98 ROC-AUC "
        "without relying on User-Agent strings, while K-Means cleanly isolates bot-heavy filter URLs from revenue-driving product templates."
    )


# ==============================================================================
# PAGE 7: RECOMMENDATIONS
# ==============================================================================
elif page == "Recommendations":
    st.title("Prioritised Prescriptive SEO Action List")

    r1, r2, r3 = st.columns(3)
    r1.metric("Total Prioritised Actions", len(actions))
    r2.metric("High-Impact Actions", int((actions["impact"] == "High").sum()))
    r3.metric(
        "Quick Wins (High Impact + Low Effort)",
        int(((actions["impact"] == "High") & (actions["effort"] == "Low")).sum()),
    )

    f1, f2, f3 = st.columns(3)
    with f1:
        impact_sel = st.multiselect(
            "Filter by Impact",
            options=["High", "Medium", "Low"],
            default=["High", "Medium", "Low"],
        )
    with f2:
        owner_sel = st.multiselect(
            "Filter by Owner",
            options=sorted(actions["owner"].unique().tolist()),
            default=sorted(actions["owner"].unique().tolist()),
        )
    with f3:
        issue_sel = st.multiselect(
            "Filter by Issue Type",
            options=sorted(actions["issue_type"].unique().tolist()),
            default=sorted(actions["issue_type"].unique().tolist()),
        )

    filtered_actions = actions[
        actions["impact"].isin(impact_sel)
        & actions["owner"].isin(owner_sel)
        & actions["issue_type"].isin(issue_sel)
    ].sort_values("priority")

    st.dataframe(filtered_actions, width="stretch")

    st.download_button(
        label="Download Filtered SEO Action List (CSV)",
        data=filtered_actions.to_csv(index=False),
        file_name="seo_action_list.csv",
        mime="text/csv",
    )

    st.info(
        "**What this means:** Executing the top three High-Impact / Low-Effort fixes—301 redirects "
        "on broken product pages, robots.txt rules for `/filter/*`, and internal link cleanups—delivers immediate SEO gains."
    )
