"""src/modeling.py

Reusable modeling, clustering, evaluation, prescriptive SEO, report formatting,
and cloud dashboard staging helpers for BDA (404) Group 13 (semicomplete.com logs).
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    adjusted_rand_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

RANDOM_STATE = 42

BEHAVIORAL_FEATURES: List[str] = [
    "n_requests",
    "req_per_hour",
    "pct_404",
    "pct_static",
    "unique_url_ratio",
    "pct_empty_ref",
    "pct_head",
    "hit_robots",
    "avg_bytes",
    "active_hours",
]

# Strictly forbidden as model inputs (rule-based target derives from these)
LEAKAGE_COLUMNS: List[str] = ["user_agent", "bot_name", "device_type", "is_bot"]

SCAN_PATTERNS = (
    "wp-login", "wp-admin", "xmlrpc", "phpmyadmin", ".env",
    ".git", "wp-content", "wlwmanifest", "cgi-bin", "config.php",
)


def df_to_md(frame: pd.DataFrame) -> str:
    """Pure-Python DataFrame-to-Markdown converter (no tabulate dependency)."""
    if frame.empty:
        return "_(No rows)_"
    cols = list(frame.columns)
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join([header, sep] + rows)


def _to_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


def load_clean_logs(csv_path: str | Path) -> pd.DataFrame:
    """Load logs_clean.csv with keep_default_na=False so empty referrers/queries stay ''."""
    df = pd.read_csv(csv_path, parse_dates=["timestamp"], keep_default_na=False)
    for col in ("is_bot", "is_static", "is_weekend", "is_outlier_bytes", "is_heavy_ip"):
        if col in df.columns:
            df[col] = _to_bool(df[col])
    for col in ("status", "bytes", "hour"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    for col in (
        "referrer_domain", "query", "path_decoded", "method", "referrer_type",
        "browser", "os", "device_type", "bot_name", "section", "status_class", "date",
    ):
        if col in df.columns:
            df[col] = df[col].astype(str)
    return df


def build_ip_features(df: pd.DataFrame, min_requests: int = 3) -> pd.DataFrame:
    """Build leak-free, vectorized IP-level behavioral features for bot detection."""
    work = df.copy()
    work["is_404"] = (work["status"] == 404).astype(float)
    work["is_static_num"] = work["is_static"].astype(float)
    work["is_empty_ref"] = (work["referrer_domain"].str.strip() == "").astype(float)
    work["is_head"] = (work["method"].str.strip().str.upper() == "HEAD").astype(float)
    work["is_robots"] = (work["path_decoded"].str.strip() == "/robots.txt").astype(float)
    work["is_bot_num"] = work["is_bot"].astype(int)

    g = work.groupby("ip", sort=False)
    feat = pd.DataFrame({
        "n_requests": g.size(),
        "pct_404": g["is_404"].mean(),
        "pct_static": g["is_static_num"].mean(),
        "n_unique_urls": g["path_decoded"].nunique(),
        "pct_empty_ref": g["is_empty_ref"].mean(),
        "pct_head": g["is_head"].mean(),
        "hit_robots": g["is_robots"].max(),
        "avg_bytes": g["bytes"].mean(),
        "active_hours": g["hour"].nunique(),
        "ts_min": g["timestamp"].min(),
        "ts_max": g["timestamp"].max(),
        "is_bot": g["is_bot_num"].max().astype(int),
    })

    feat["unique_url_ratio"] = feat["n_unique_urls"] / feat["n_requests"]
    span_sec = (feat["ts_max"] - feat["ts_min"]).dt.total_seconds()
    feat["req_per_hour"] = feat["n_requests"] / (span_sec.clip(lower=3600) / 3600.0)

    feat = feat[feat["n_requests"] >= min_requests].copy()
    cols = BEHAVIORAL_FEATURES + ["is_bot"]
    feat = feat[cols].astype({c: float for c in BEHAVIORAL_FEATURES})
    feat["is_bot"] = feat["is_bot"].astype(int)
    feat.index.name = "ip"
    return feat


def evaluate_bot_models(
    feat: pd.DataFrame,
    test_size: float = 0.2,
    n_splits: int = 5,
    random_state: int = RANDOM_STATE,
) -> Dict:
    """Compare Dummy, Logistic Regression, tuned Random Forest, Gradient Boosting, and SVM."""
    X = feat[BEHAVIORAL_FEATURES].copy()
    y = feat["is_bot"].astype(int).copy()

    overlap = set(X.columns).intersection(LEAKAGE_COLUMNS)
    if overlap:
        raise ValueError(f"Data leakage detected! Forbidden columns present: {overlap}")

    class_counts = y.value_counts().sort_index()
    min_class = int(class_counts.min())
    effective_splits = max(2, min(n_splits, min_class))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=random_state
    )
    cv = StratifiedKFold(n_splits=effective_splits, shuffle=True, random_state=random_state)

    rf_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("model", RandomForestClassifier(class_weight="balanced", random_state=random_state, n_jobs=-1)),
    ])
    rf_grid = GridSearchCV(
        rf_pipe,
        param_grid={
            "model__n_estimators": [100, 300],
            "model__max_depth": [None, 10, 20],
            "model__min_samples_leaf": [1, 2],
        },
        cv=cv,
        scoring="f1",
        n_jobs=-1,
    )
    rf_grid.fit(X_train, y_train)
    best_rf = rf_grid.best_estimator_

    models = {
        "Dummy Baseline (Most Frequent)": DummyClassifier(strategy="most_frequent"),
        "Logistic Regression (Balanced)": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=random_state)),
        ]),
        "Random Forest (Tuned)": best_rf,
        "Gradient Boosting": Pipeline([
            ("scaler", StandardScaler()),
            ("model", GradientBoostingClassifier(random_state=random_state)),
        ]),
        "SVM - RBF (Balanced)": Pipeline([
            ("scaler", StandardScaler()),
            ("model", SVC(kernel="rbf", class_weight="balanced", probability=True, random_state=random_state)),
        ]),
    }

    rows = []
    fitted = {}
    for name, pipe in models.items():
        if name != "Random Forest (Tuned)":
            pipe.fit(X_train, y_train)
        fitted[name] = pipe

        y_pred = pipe.predict(X_test)
        y_prob = pipe.predict_proba(X_test)[:, 1] if hasattr(pipe, "predict_proba") else y_pred.astype(float)

        cv_f1 = cross_val_score(pipe, X, y, cv=cv, scoring="f1")
        cv_auc = cross_val_score(pipe, X, y, cv=cv, scoring="roc_auc")

        rows.append({
            "model": name,
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "cv_f1_5fold": round(float(cv_f1.mean()), 4),
            "cv_f1_std": round(float(cv_f1.std()), 4),
            "cv_auc_5fold": round(float(cv_auc.mean()), 4),
        })

    metrics_df = pd.DataFrame(rows)
    rf_imp = best_rf.named_steps["model"].feature_importances_
    lr_coef = fitted["Logistic Regression (Balanced)"].named_steps["model"].coef_[0]
    importance_df = (
        pd.DataFrame({
            "feature": BEHAVIORAL_FEATURES,
            "importance": np.round(rf_imp, 4),
            "lr_coefficient": np.round(lr_coef, 4),
        })
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )

    return {
        "metrics": metrics_df,
        "importance": importance_df,
        "fitted_models": fitted,
        "best_rf_params": rf_grid.best_params_,
        "X_train": X_train, "X_test": X_test,
        "y_train": y_train, "y_test": y_test,
        "class_counts": class_counts,
        "effective_cv_splits": effective_splits,
    }


def find_disguised_bots(
    df: pd.DataFrame,
    feat: pd.DataFrame,
    model: Pipeline,
    cv_splits: int = 5,
    prob_threshold: float = 0.8,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Identify human-labeled IPs with bot probability > threshold + OOF scores."""
    X = feat[BEHAVIORAL_FEATURES]
    y = feat["is_bot"].astype(int)
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=RANDOM_STATE)

    scored = feat.copy()
    scored["bot_probability"] = np.round(model.predict_proba(X)[:, 1], 4)
    scored["oof_bot_probability"] = np.round(
        cross_val_predict(model, X, y, cv=cv, method="predict_proba")[:, 1], 4
    )

    browser_mode = df.groupby("ip")["browser"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else "Unknown")
    os_mode = df.groupby("ip")["os"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else "Unknown")
    scored["claimed_browser"] = (
        browser_mode.reindex(scored.index).fillna("Unknown")
        + " / "
        + os_mode.reindex(scored.index).fillna("Unknown")
    )

    human_scored = scored[scored["is_bot"] == 0].sort_values(
        ["bot_probability", "oof_bot_probability", "n_requests"],
        ascending=[False, False, False],
    )
    cols = [
        "ip", "n_requests", "bot_probability", "oof_bot_probability",
        "pct_404", "req_per_hour", "pct_empty_ref", "hit_robots",
        "unique_url_ratio", "claimed_browser",
    ]
    disguised = human_scored[human_scored["bot_probability"] > prob_threshold].reset_index()[cols]
    borderline = human_scored.head(10).reset_index()[cols]

    human_logs = df[~df["is_bot"]].copy()
    flagged_ips = set(disguised["ip"].tolist())
    clean_human_logs = human_logs[~human_logs["ip"].isin(flagged_ips)].copy()

    def _stats(sub: pd.DataFrame, label: str) -> dict:
        n = len(sub)
        return {
            "cohort": label,
            "requests": n,
            "unique_ips": int(sub["ip"].nunique()) if n else 0,
            "pct_404": round(float((sub["status"] == 404).mean() * 100), 2) if n else 0.0,
            "pct_static": round(float(sub["is_static"].mean() * 100), 2) if n else 0.0,
            "single_hit_ip_rate_pct": round(
                float((sub.groupby("ip").size() == 1).mean() * 100), 2
            ) if n else 0.0,
        }

    impact_df = pd.DataFrame([
        _stats(human_logs, "Rule-based Human (incl. disguised bots)"),
        _stats(clean_human_logs, "Filtered Human (excl. disguised bots)"),
    ])
    return disguised, borderline, impact_df


def build_page_table(
    df: pd.DataFrame,
    min_hits: int = 5,
    fallback_min_hits: int = 3,
    min_pages_target: int = 40,
) -> Tuple[pd.DataFrame, int, range]:
    """Aggregate non-static pages by path_decoded for K-Means clustering."""
    non_static = df[~df["is_static"]].copy()
    non_static["is_err"] = (non_static["status"] >= 400).astype(float)
    non_static["is_redir"] = ((non_static["status"] >= 300) & (non_static["status"] < 400)).astype(float)
    non_static["is_bot_num"] = non_static["is_bot"].astype(float)
    non_static["is_search"] = (non_static["referrer_type"] == "search").astype(float)

    g = non_static.groupby("path_decoded", sort=False)
    pg = pd.DataFrame({
        "hits": g.size(),
        "unique_ips": g["ip"].nunique(),
        "avg_bytes": g["bytes"].mean(),
        "error_rate": g["is_err"].mean(),
        "redirect_rate": g["is_redir"].mean(),
        "bot_share": g["is_bot_num"].mean(),
        "search_share": g["is_search"].mean(),
    }).reset_index()

    used_min_hits = min_hits
    k_range = range(2, 7)
    pg_filtered = pg[pg["hits"] >= min_hits].copy()
    if len(pg_filtered) < min_pages_target:
        pg_filtered = pg[pg["hits"] >= fallback_min_hits].copy()
        used_min_hits = fallback_min_hits
        k_range = range(2, 6)

    return pg_filtered.reset_index(drop=True), used_min_hits, k_range


def scale_page_features(pg: pd.DataFrame) -> np.ndarray:
    """Apply np.log1p to skewed count/size features, then StandardScaler on all 7 features."""
    cols_log = ["hits", "unique_ips", "avg_bytes"]
    cols_raw = ["error_rate", "redirect_rate", "bot_share", "search_share"]
    X_raw = np.log1p(pg[cols_log].clip(lower=0)).join(pg[cols_raw])
    return StandardScaler().fit_transform(X_raw)


def evaluate_kmeans_range(
    Z: np.ndarray,
    k_range: range,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Evaluate inertia, silhouette score, and seed-stability ARI across k."""
    rows = []
    for k in k_range:
        if k >= len(Z):
            break
        km = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit(Z)
        km_alt = KMeans(n_clusters=k, n_init=10, random_state=random_state + 7).fit(Z)
        rows.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette": round(float(silhouette_score(Z, km.labels_)), 4),
            "stability_ari": round(float(adjusted_rand_score(km.labels_, km_alt.labels_)), 4),
            "min_cluster_size": int(pd.Series(km.labels_).value_counts().min()),
        })
    return pd.DataFrame(rows)


def auto_name_clusters(profile_df: pd.DataFrame) -> Dict[int, str]:
    """Assign readable labels suited to a technical blog and presentation site."""
    names: Dict[int, str] = {}
    used = set()
    for cid, row in profile_df.iterrows():
        if row["error_rate"] >= 0.30:
            candidate = "Error-Prone / Broken URLs"
        elif row["redirect_rate"] >= 0.30:
            candidate = "Redirect-Heavy Legacy URLs"
        elif row["avg_bytes"] >= profile_df["avg_bytes"].quantile(0.75) and row["avg_bytes"] > 100_000:
            candidate = "Heavy Download / Media Pages"
        elif row["bot_share"] >= 0.55 and row["search_share"] <= 0.15:
            candidate = "Bot-Heavy Low-Value URLs"
        elif row["search_share"] >= profile_df["search_share"].median() and row["error_rate"] < 0.15:
            candidate = "High-Value Organic Articles"
        else:
            candidate = "General Content & Utility Pages"

        label = candidate
        suffix = 2
        while label in used:
            label = f"{candidate} ({suffix})"
            suffix += 1
        used.add(label)
        names[int(cid)] = label
    return names


def is_security_scan(path: str) -> bool:
    p = str(path).lower()
    return any(tok in p for tok in SCAN_PATTERNS)


def build_temp_eda_tables(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """In-memory EDA fallback tables matching Ali's schema (never overwrites Ali's files)."""
    e404 = df[df["status"] == 404].copy()
    if not e404.empty:
        top_ref = (
            e404.groupby(["path_decoded", "referrer_type"]).size()
            .reset_index(name="c")
            .sort_values(["path_decoded", "c"], ascending=[True, False])
            .drop_duplicates("path_decoded")
            .set_index("path_decoded")["referrer_type"]
        )
        top_404 = pd.DataFrame({
            "hits": e404.groupby("path_decoded").size(),
            "unique_ips": e404.groupby("path_decoded")["ip"].nunique(),
            "bot_share": e404.groupby("path_decoded")["is_bot"].mean(),
        }).reset_index()
        top_404["top_referrer_type"] = top_404["path_decoded"].map(top_ref).fillna("direct")
        top_404["is_scan"] = top_404["path_decoded"].apply(is_security_scan)
        top_404 = top_404.sort_values("hits", ascending=False).head(30).reset_index(drop=True)
    else:
        top_404 = pd.DataFrame(columns=["path_decoded", "hits", "unique_ips", "bot_share", "top_referrer_type", "is_scan"])

    bots = df[df["is_bot"]].copy()
    if not bots.empty:
        bots["is_waste"] = (bots["query"] != "") | bots["is_static"] | (bots["status"] == 404)
        bot_summary = pd.DataFrame({
            "requests": bots.groupby("bot_name").size(),
            "unique_ips": bots.groupby("bot_name")["ip"].nunique(),
            "pct_404": bots.groupby("bot_name")["status"].apply(lambda s: (s == 404).mean()),
            "pct_query_or_static": bots.groupby("bot_name")["is_waste"].mean(),
            "avg_bytes": bots.groupby("bot_name")["bytes"].mean(),
        }).reset_index().sort_values("requests", ascending=False)
    else:
        bot_summary = pd.DataFrame(columns=["bot_name", "requests", "unique_ips", "pct_404", "pct_query_or_static", "avg_bytes"])

    r5 = df[((df["status"] >= 300) & (df["status"] < 400)) | (df["status"] >= 500)].copy()
    if not r5.empty:
        redirects_5xx = (
            r5.groupby(["path_decoded", "status", "status_class"])
            .agg(hits=("ip", "size"), bot_share=("is_bot", "mean"))
            .reset_index()
            .sort_values("hits", ascending=False)
            .head(30)
        )
    else:
        redirects_5xx = pd.DataFrame(columns=["path_decoded", "status", "status_class", "hits", "bot_share"])

    heavy_pages = (
        df.groupby(["path_decoded", "section"])
        .agg(
            hits=("bytes", "size"),
            avg_bytes=("bytes", "mean"),
            p95_bytes=("bytes", lambda s: float(np.percentile(s, 95))),
        )
        .reset_index()
    )
    heavy_pages = heavy_pages[heavy_pages["hits"] >= 5].sort_values("p95_bytes", ascending=False).head(20)

    return {
        "top_404": top_404,
        "bot_summary": bot_summary,
        "redirects_and_5xx": redirects_5xx,
        "heavy_pages": heavy_pages,
    }


def build_dashboard_staging_tables(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Generate compact semicomplete.com EDA tables for dashboard staging in Drive."""
    base_eda = build_temp_eda_tables(df)
    work = df.copy()
    work["date_str"] = work["timestamp"].dt.strftime("%Y-%m-%d")
    work["hour_ts"] = work["timestamp"].dt.floor("h")
    work["is_4xx"] = work["status_class"] == "4xx"
    work["is_5xx"] = work["status_class"] == "5xx"
    work["is_human"] = ~work["is_bot"]
    work["traffic_type"] = np.where(work["is_bot"], "Bot", "Human")

    daily_traffic = (
        work.groupby("date_str", as_index=False)
        .agg(
            requests=("ip", "size"),
            human_requests=("is_human", "sum"),
            bot_requests=("is_bot", "sum"),
            errors_4xx=("is_4xx", "sum"),
            errors_5xx=("is_5xx", "sum"),
            unique_ips=("ip", "nunique"),
        )
        .rename(columns={"date_str": "date"})
        .sort_values("date")
    )

    hourly_traffic = (
        work.groupby("hour_ts", as_index=False)
        .agg(
            requests=("ip", "size"),
            human_requests=("is_human", "sum"),
            bot_requests=("is_bot", "sum"),
            errors_4xx=("is_4xx", "sum"),
            errors_5xx=("is_5xx", "sum"),
        )
        .rename(columns={"hour_ts": "timestamp_hour"})
        .sort_values("timestamp_hour")
    )

    hourly_heatmap = (
        work.groupby(["date_str", "hour"], as_index=False)
        .agg(
            human_requests=("is_human", "sum"),
            bot_requests=("is_bot", "sum"),
            total_requests=("ip", "size"),
        )
        .rename(columns={"date_str": "date"})
        .sort_values(["date", "hour"])
    )

    status_summary = (
        work.groupby(["status_class", "status", "traffic_type"], as_index=False)
        .agg(requests=("ip", "size"))
    )
    status_summary["share_pct"] = (status_summary["requests"] / max(len(work), 1) * 100).round(2)

    referrers = (
        work.groupby(["referrer_type", "referrer_domain", "traffic_type"], as_index=False)
        .agg(requests=("ip", "size"), unique_ips=("ip", "nunique"))
        .sort_values("requests", ascending=False)
        .head(40)
    )
    referrers["referrer_domain"] = referrers["referrer_domain"].replace("", "(direct)")

    devices_browsers = (
        work.groupby(["device_type", "browser", "traffic_type"], as_index=False)
        .agg(requests=("ip", "size"), unique_ips=("ip", "nunique"))
        .sort_values("requests", ascending=False)
        .head(30)
    )

    s_df = work[~work["is_static"]].sort_values(["ip", "timestamp"]).copy()
    gap = s_df.groupby("ip")["timestamp"].diff().dt.total_seconds().fillna(0)
    s_df["new_sess"] = (gap > 1800).astype(int)
    s_df["session_id"] = s_df["ip"] + "_" + s_df.groupby("ip")["new_sess"].cumsum().astype(str)

    sess_agg = s_df.groupby(["session_id", "is_bot"], as_index=False).agg(
        pages=("path_decoded", "size"),
        t_start=("timestamp", "min"),
        t_end=("timestamp", "max"),
        entry_page=("path_decoded", "first"),
        exit_page=("path_decoded", "last"),
    )
    sess_agg["duration_sec"] = (sess_agg["t_end"] - sess_agg["t_start"]).dt.total_seconds()
    sess_agg["is_bounce"] = sess_agg["pages"] == 1

    human_s = sess_agg[~sess_agg["is_bot"]]
    bot_s = sess_agg[sess_agg["is_bot"]]
    session_kpis = pd.DataFrame([{
        "total_sessions": int(len(sess_agg)),
        "avg_pages_per_session": round(float(sess_agg["pages"].mean()), 2) if len(sess_agg) else 0.0,
        "avg_session_duration_sec": round(float(sess_agg["duration_sec"].mean()), 1) if len(sess_agg) else 0.0,
        "bounce_rate": round(float(sess_agg["is_bounce"].mean()), 4) if len(sess_agg) else 0.0,
        "human_bounce_rate": round(float(human_s["is_bounce"].mean()), 4) if len(human_s) else 0.0,
        "bot_bounce_rate": round(float(bot_s["is_bounce"].mean()), 4) if len(bot_s) else 0.0,
    }])

    search_hits = s_df[s_df["referrer_type"] == "search"]
    if not search_hits.empty:
        search_landing = (
            search_hits.groupby(["path_decoded", "section"], as_index=False)
            .agg(search_hits=("ip", "size"), unique_visitors=("ip", "nunique"))
            .sort_values("search_hits", ascending=False)
            .head(20)
        )
    else:
        search_landing = pd.DataFrame(columns=["path_decoded", "section", "search_hits", "unique_visitors"])

    entries = sess_agg["entry_page"].value_counts()
    exits = sess_agg["exit_page"].value_counts()
    entry_exit = pd.DataFrame({"entries": entries, "exits": exits}).fillna(0).astype(int)
    entry_exit["exit_rate"] = (entry_exit["exits"] / (entry_exit["entries"] + entry_exit["exits"]).clip(lower=1)).round(3)
    bounces = sess_agg[sess_agg["is_bounce"]]["entry_page"].value_counts()
    entry_exit["bounce_rate"] = (bounces.reindex(entry_exit.index).fillna(0) / entry_exit["entries"].clip(lower=1)).round(3)
    entry_exit = entry_exit.sort_values("entries", ascending=False).head(20).reset_index().rename(columns={"index": "path_decoded"})

    s_df["next_page"] = s_df.groupby("session_id")["path_decoded"].shift(-1)
    trans = s_df.dropna(subset=["next_page"])
    trans = trans[trans["path_decoded"] != trans["next_page"]]
    top_transitions = (
        trans.groupby(["path_decoded", "next_page"], as_index=False)
        .size()
        .rename(columns={"path_decoded": "source_page", "next_page": "target_page", "size": "transitions"})
        .sort_values("transitions", ascending=False)
        .head(20)
    )

    return {
        **base_eda,
        "daily_traffic": daily_traffic,
        "hourly_traffic": hourly_traffic,
        "hourly_heatmap": hourly_heatmap,
        "status_summary": status_summary,
        "referrers": referrers,
        "devices_browsers": devices_browsers,
        "session_kpis": session_kpis,
        "search_landing_pages": search_landing,
        "entry_exit_pages": entry_exit,
        "top_transitions": top_transitions,
    }


def build_seo_action_list(
    top_404: pd.DataFrame,
    bot_summary: pd.DataFrame,
    redirects_5xx: pd.DataFrame,
    heavy_pages: pd.DataFrame,
    disguised_bots: pd.DataFrame,
    page_clusters: pd.DataFrame,
) -> pd.DataFrame:
    """Build ranked prescriptive SEO action list tailored to a technical blog."""
    records = []

    if not top_404.empty:
        t4 = top_404.copy()
        if "is_scan" not in t4.columns:
            t4["is_scan"] = t4["path_decoded"].apply(is_security_scan)
        if "top_referrer_type" not in t4.columns:
            t4["top_referrer_type"] = "direct"

        def _action_404(r):
            if bool(r["is_scan"]):
                return "Ignore for SEO; block scanner probes at firewall/fail2ban"
            if r["top_referrer_type"] == "internal":
                return "Fix the broken internal link on the referring article/page"
            if r["top_referrer_type"] in ("search", "other"):
                return "Add a 301 redirect to the closest live article or presentation"
            return "Review: restore the page or return 410 Gone"

        ext_ref = t4["top_referrer_type"].isin(["search", "other"])
        t4["score"] = (
            t4["hits"]
            * (1.0 + (1.0 - t4["bot_share"]))
            * np.where(ext_ref, 1.5, 1.0)
            * np.where(t4["is_scan"].astype(bool), 0.1, 1.0)
        )
        for _, r in t4.sort_values("score", ascending=False).head(10).iterrows():
            records.append({
                "issue_type": "Broken link (404)",
                "target": r["path_decoded"],
                "evidence": f"{int(r['hits'])} hits, {int(r['unique_ips'])} IPs, {r['bot_share']:.0%} bot, ref: {r['top_referrer_type']}",
                "recommended_action": _action_404(r),
                "score": float(r["score"]),
                "effort": "Low",
                "owner": "Developer / Content",
            })

    if not bot_summary.empty and "pct_query_or_static" in bot_summary.columns:
        for _, r in bot_summary.iterrows():
            if "googlebot" in str(r["bot_name"]).lower() and r["pct_query_or_static"] > 0.20:
                records.append({
                    "issue_type": "Crawl-budget waste",
                    "target": f"{r['bot_name']} crawl mix",
                    "evidence": f"{r['pct_query_or_static']:.1%} of {int(r['requests'])} requests hit query/static/404 URLs",
                    "recommended_action": "Disallow non-essential query paths in robots.txt, add canonical tags, fix 404s",
                    "score": float(r["requests"]) * float(r["pct_query_or_static"]) * 1.5,
                    "effort": "Low",
                    "owner": "SEO team / Developer",
                })

    if not redirects_5xx.empty:
        for _, r in redirects_5xx[redirects_5xx["status_class"] == "3xx"].head(5).iterrows():
            records.append({
                "issue_type": "Redirect-heavy URLs",
                "target": r["path_decoded"],
                "evidence": f"{int(r['hits'])} HTTP {int(r['status'])} hits ({r['bot_share']:.0%} bot)",
                "recommended_action": "Update internal links and sitemaps directly to the final destination URL",
                "score": float(r["hits"]) * 1.1,
                "effort": "Low",
                "owner": "Developer",
            })
        for _, r in redirects_5xx[redirects_5xx["status_class"] == "5xx"].head(5).iterrows():
            records.append({
                "issue_type": "Server errors",
                "target": r["path_decoded"],
                "evidence": f"{int(r['hits'])} HTTP {int(r['status'])} errors",
                "recommended_action": "Inspect Apache/application error logs, fix root cause, and monitor uptime",
                "score": float(r["hits"]) * 3.0,
                "effort": "Medium",
                "owner": "Developer",
            })

    if not heavy_pages.empty:
        p95_thresh = max(100_000.0, float(heavy_pages["p95_bytes"].median()))
        for _, r in heavy_pages[heavy_pages["p95_bytes"] >= p95_thresh].head(5).iterrows():
            mb = float(r["p95_bytes"]) / (1024 * 1024)
            records.append({
                "issue_type": "Heavy pages",
                "target": r["path_decoded"],
                "evidence": f"{int(r['hits'])} hits, p95 response size {mb:.2f} MB (proxy for load weight)",
                "recommended_action": "Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching",
                "score": float(r["hits"]) * (1.0 + mb),
                "effort": "Medium",
                "owner": "Developer",
            })

    if not disguised_bots.empty:
        top_disg = disguised_bots.head(5)
        total_d_hits = int(top_disg["n_requests"].sum())
        records.append({
            "issue_type": "Disguised/aggressive bots",
            "target": f"Top {len(top_disg)} flagged IPs (e.g., {top_disg.iloc[0]['ip']})",
            "evidence": f"{total_d_hits} requests, bot_probability > 0.80 under browser User-Agents",
            "recommended_action": "Apply rate-limiting or challenge rules; exclude flagged IPs from human analytics",
            "score": float(total_d_hits) * 1.4,
            "effort": "Medium",
            "owner": "Developer / SEO team",
        })

    if not page_clusters.empty:
        grp = page_clusters.groupby("cluster_name", as_index=False).agg(
            pages=("path_decoded", "count"),
            hits=("hits", "sum"),
            bot_share=("bot_share", "mean"),
            search_share=("search_share", "mean"),
        )
        for _, r in grp.iterrows():
            if "Bot-Heavy" in r["cluster_name"] or (r["bot_share"] > 0.55 and r["search_share"] < 0.15):
                records.append({
                    "issue_type": "Low-value page clusters",
                    "target": f"Cluster: {r['cluster_name']}",
                    "evidence": f"{int(r['pages'])} pages, {int(r['hits'])} hits, {r['bot_share']:.0%} avg bot share",
                    "recommended_action": "Add noindex on thin utility pages, prune internal links, or consolidate URLs",
                    "score": float(r["hits"]) * 0.9,
                    "effort": "Medium",
                    "owner": "SEO / Content team",
                })
            elif "High-Value" in r["cluster_name"] or r["search_share"] >= grp["search_share"].max():
                records.append({
                    "issue_type": "High-value pages",
                    "target": f"Cluster: {r['cluster_name']}",
                    "evidence": f"{int(r['pages'])} pages, {int(r['hits'])} hits, {r['search_share']:.0%} avg search share",
                    "recommended_action": "Deepen technical content, strengthen internal cross-linking, and protect page speed",
                    "score": float(r["hits"]) * 1.0,
                    "effort": "Medium",
                    "owner": "Content team",
                })

    actions = pd.DataFrame(records)
    if actions.empty:
        return pd.DataFrame(columns=[
            "priority", "issue_type", "target", "evidence",
            "recommended_action", "impact", "effort", "owner"
        ])

    q50, q85 = actions["score"].quantile([0.50, 0.85])
    if q50 == q85:
        actions["impact"] = np.where(actions["score"] >= q85, "High", "Medium")
    else:
        actions["impact"] = pd.cut(
            actions["score"],
            bins=[-np.inf, q50, q85, np.inf],
            labels=["Low", "Medium", "High"],
        ).astype(str)

    impact_rank = {"High": 0, "Medium": 1, "Low": 2}
    actions["_irank"] = actions["impact"].map(impact_rank)
    actions = actions.sort_values(["_irank", "score"], ascending=[True, False]).reset_index(drop=True)
    actions.insert(0, "priority", np.arange(1, len(actions) + 1))
    return actions[["priority", "issue_type", "target", "evidence", "recommended_action", "impact", "effort", "owner"]]
