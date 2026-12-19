"""scripts/make_dummy_dashboard_data.py

Generates realistic dummy CSVs in dashboard/data/ matching the exact Group 13
Data Contract so all 7 Streamlit dashboard pages can be built and tested
immediately in parallel while Anoushey and Ali finalize full-scale outputs.

Usage (from repository root):
    python scripts/make_dummy_dashboard_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "dashboard" / "data"


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    # 1. daily_traffic.csv (14 days of Zanbil.ir e-commerce traffic)
    dates = pd.date_range("2019-01-22", periods=14, freq="D")
    human_req = rng.integers(145_000, 215_000, size=14)
    bot_req = rng.integers(48_000, 82_000, size=14)
    total_req = human_req + bot_req
    err_4xx = (total_req * rng.uniform(0.032, 0.058, size=14)).astype(int)
    err_5xx = (total_req * rng.uniform(0.002, 0.008, size=14)).astype(int)
    unique_ips = (human_req * rng.uniform(0.085, 0.115, size=14)).astype(int)

    daily_traffic = pd.DataFrame({
        "date": dates.strftime("%Y-%m-%d"),
        "requests": total_req,
        "human_requests": human_req,
        "bot_requests": bot_req,
        "errors_4xx": err_4xx,
        "errors_5xx": err_5xx,
        "unique_ips": unique_ips,
    })
    daily_traffic.to_csv(DATA_DIR / "daily_traffic.csv", index=False)

    # 2. session_kpis.csv
    session_kpis = pd.DataFrame([{
        "total_sessions": 412_850,
        "avg_pages_per_session": 4.35,
        "avg_session_duration_sec": 218.4,
        "bounce_rate": 0.412,
        "human_bounce_rate": 0.368,
        "bot_bounce_rate": 0.584,
    }])
    session_kpis.to_csv(DATA_DIR / "session_kpis.csv", index=False)

    # 3. status_summary.csv
    status_rows = [
        ("2xx", 200, "Human", 2_180_400),
        ("2xx", 200, "Bot", 712_300),
        ("3xx", 301, "Human", 94_200),
        ("3xx", 301, "Bot", 68_500),
        ("3xx", 302, "Human", 41_100),
        ("3xx", 302, "Bot", 19_800),
        ("4xx", 404, "Human", 76_400),
        ("4xx", 404, "Bot", 64_900),
        ("4xx", 403, "Human", 4_120),
        ("4xx", 403, "Bot", 12_450),
        ("5xx", 500, "Human", 6_850),
        ("5xx", 500, "Bot", 4_320),
        ("5xx", 503, "Human", 3_190),
        ("5xx", 503, "Bot", 2_890),
    ]
    status_df = pd.DataFrame(
        status_rows, columns=["status_class", "status", "traffic_type", "requests"]
    )
    status_df["share_pct"] = (
        status_df["requests"] / status_df["requests"].sum() * 100
    ).round(2)
    status_df.to_csv(DATA_DIR / "status_summary.csv", index=False)

    # 4. top_404.csv
    top_404 = pd.DataFrame([
        ("/product/samsung-galaxy-s8-plus-64gb", 18_420, 4_110, 0.24, "search", False),
        ("/filter/brand-nokia-lumia", 14_890, 2_980, 0.41, "internal", False),
        ("/product/lg-oled-55b7v-tv", 11_640, 3_210, 0.19, "search", False),
        ("/category/home-appliances-discount-2018", 9_850, 2_450, 0.33, "other", False),
        ("/product/apple-iphone-7-128gb-jetblack", 8_920, 2_190, 0.22, "search", False),
        ("/wp-login.php", 7_410, 88, 0.99, "direct", True),
        ("/.env", 6_320, 54, 1.00, "direct", True),
        ("/filter/price-1000000-to-2000000", 5_980, 1_120, 0.62, "internal", False),
        ("/product/asus-zenfone-3-ze552kl", 5_430, 1_540, 0.28, "other", False),
        ("/phpmyadmin/index.php", 4_890, 42, 1.00, "direct", True),
        ("/blog/best-laptops-under-5m", 4_210, 1_380, 0.15, "search", False),
        ("/product/sony-ps4-slim-500gb", 3_870, 1_190, 0.21, "internal", False),
    ], columns=[
        "path_decoded", "hits", "unique_ips", "bot_share",
        "top_referrer_type", "is_scan"
    ])
    top_404.to_csv(DATA_DIR / "top_404.csv", index=False)

    # 5. redirects_and_5xx.csv
    redirects_5xx = pd.DataFrame([
        ("/category/mobile", 301, "3xx", 48_900, 0.38, "Legacy slug -> /category/mobile-phones"),
        ("/product/14289", 301, "3xx", 31_400, 0.44, "Numeric ID -> canonical slug"),
        ("/filter/sort-cheapest", 302, "3xx", 22_150, 0.52, "Temporary redirect loop on filter"),
        ("/search?q=iphone", 500, "5xx", 4_820, 0.31, "Search backend timeout during peak hours"),
        ("/cart/apply-voucher", 502, "5xx", 2_940, 0.12, "Upstream gateway error on promo check"),
        ("/filter/brand-samsung-2019", 503, "5xx", 2_310, 0.49, "Service unavailable under bot burst"),
    ], columns=[
        "path_decoded", "status", "status_class", "hits", "bot_share", "target_or_note"
    ])
    redirects_5xx.to_csv(DATA_DIR / "redirects_and_5xx.csv", index=False)

    # 6. heavy_pages.csv
    heavy_pages = pd.DataFrame([
        ("/image/banner/winter-sale-hero.png", "/image", 94_200, 1_840_000, 2_450_000),
        ("/product/samsung-qled-65q8c", "/product", 28_400, 1_420_000, 1_980_000),
        ("/category/refrigerators-side-by-side", "/category", 36_100, 1_290_000, 1_760_000),
        ("/image/gallery/washing-machine-4k.jpg", "/image", 51_800, 1_610_000, 2_120_000),
        ("/brand/bosch-home-appliances", "/brand", 19_750, 1_150_000, 1_540_000),
    ], columns=["path_decoded", "section", "hits", "avg_bytes", "p95_bytes"])
    heavy_pages.to_csv(DATA_DIR / "heavy_pages.csv", index=False)

    # 7. bot_summary.csv
    bot_summary = pd.DataFrame([
        ("Googlebot", 312_400, 148, 0.068, 0.274, 48_200),
        ("Bingbot", 148_900, 92, 0.082, 0.310, 51_400),
        ("AhrefsBot", 118_600, 64, 0.114, 0.445, 42_900),
        ("SemrushBot", 96_400, 51, 0.109, 0.418, 44_100),
        ("YandexBot", 74_200, 39, 0.075, 0.260, 49_800),
        ("MJ12bot", 58_300, 28, 0.148, 0.520, 39_500),
        ("Python-urllib / Scrapers", 76_370, 215, 0.192, 0.610, 35_200),
    ], columns=[
        "bot_name", "requests", "unique_ips", "pct_404",
        "pct_query_or_static", "avg_bytes"
    ])
    bot_summary.to_csv(DATA_DIR / "bot_summary.csv", index=False)

    # 8. disguised_bots.csv
    disguised_bots = pd.DataFrame([
        ("185.143.223.41", 19_840, 0.984, 0.142, 412.5, "Chrome / Windows"),
        ("91.98.114.88", 15_620, 0.967, 0.118, 325.4, "Firefox / Linux"),
        ("5.160.247.19", 12_490, 0.941, 0.095, 260.2, "Chrome / Android"),
        ("194.5.175.102", 10_870, 0.918, 0.164, 226.5, "Safari / macOS"),
        ("46.209.138.77", 8_940, 0.892, 0.088, 186.3, "Chrome / Windows"),
        ("79.175.154.23", 7_310, 0.854, 0.131, 152.3, "Edge / Windows"),
    ], columns=[
        "ip", "n_requests", "bot_probability", "pct_404",
        "req_per_hour", "claimed_browser"
    ])
    disguised_bots.to_csv(DATA_DIR / "disguised_bots.csv", index=False)

    # 9. hourly_heatmap.csv (7 days x 24 hours)
    days = [
        ("Monday", 0), ("Tuesday", 1), ("Wednesday", 2),
        ("Thursday", 3), ("Friday", 4), ("Saturday", 5), ("Sunday", 6)
    ]
    heat_rows = []
    for day_name, day_num in days:
        weekend_factor = 0.82 if day_name in ("Thursday", "Friday") else 1.0
        for hr in range(24):
            # Realistic diurnal curve peaking between 11:00 and 21:00
            diurnal = 0.25 + 0.75 * np.exp(-((hr - 16) ** 2) / 28.0)
            h_req = int(14_000 * diurnal * weekend_factor + rng.integers(-450, 450))
            b_req = int(3_400 + rng.integers(-350, 450))
            heat_rows.append((day_name, day_num, hr, h_req, b_req, h_req + b_req))
    hourly_heatmap = pd.DataFrame(
        heat_rows,
        columns=[
            "day_of_week", "day_num", "hour",
            "human_requests", "bot_requests", "total_requests"
        ],
    )
    hourly_heatmap.to_csv(DATA_DIR / "hourly_heatmap.csv", index=False)

    # 10. referrers.csv
    referrers = pd.DataFrame([
        ("direct", "(direct)", "Human", 912_400, 118_500),
        ("direct", "(direct)", "Bot", 764_200, 1_120),
        ("search", "www.google.com", "Human", 845_300, 142_800),
        ("search", "www.google.com", "Bot", 18_400, 95),
        ("internal", "zanbil.ir", "Human", 498_600, 84_200),
        ("internal", "zanbil.ir", "Bot", 82_100, 210),
        ("other", "torob.com", "Human", 142_800, 31_400),
        ("other", "emalls.ir", "Human", 88_400, 19_200),
        ("social", "t.me", "Human", 54_200, 14_600),
        ("social", "www.instagram.com", "Human", 31_900, 9_800),
    ], columns=["referrer_type", "referrer_domain", "traffic_type", "requests", "unique_ips"])
    referrers.to_csv(DATA_DIR / "referrers.csv", index=False)

    # 11. search_landing_pages.csv
    search_landing = pd.DataFrame([
        ("/product/samsung-galaxy-a50", "/product", 64_200, 28_400, 0.31),
        ("/category/mobile-phones", "/category", 58_900, 24_100, 0.34),
        ("/product/lg-washing-machine-8kg", "/product", 44_300, 19_800, 0.29),
        ("/category/led-tv", "/category", 39_100, 17_200, 0.36),
        ("/product/xiaomi-redmi-note-7", "/product", 35_800, 16_400, 0.32),
        ("/brand/samsung", "/brand", 29_400, 13_100, 0.38),
    ], columns=["path_decoded", "section", "search_hits", "unique_visitors", "bounce_rate"])
    search_landing.to_csv(DATA_DIR / "search_landing_pages.csv", index=False)

    # 12. entry_exit_pages.csv
    entry_exit = pd.DataFrame([
        ("/", 98_400, 41_200, 0.24, 0.33),
        ("/category/mobile-phones", 74_200, 38_900, 0.28, 0.35),
        ("/product/samsung-galaxy-a50", 64_200, 49_800, 0.44, 0.31),
        ("/search", 42_100, 36_400, 0.49, 0.46),
        ("/cart/checkout", 12_800, 29_400, 0.58, 0.19),
    ], columns=["path_decoded", "entries", "exits", "exit_rate", "bounce_rate"])
    entry_exit.to_csv(DATA_DIR / "entry_exit_pages.csv", index=False)

    # 13. top_transitions.csv (for Sankey diagram)
    transitions = pd.DataFrame([
        ("Home (/)", "Category (/category/*)", 68_400),
        ("Home (/)", "Search (/search)", 31_200),
        ("Search Landing", "Product (/product/*)", 84_500),
        ("Search Landing", "Filter (/filter/*)", 29_800),
        ("Category (/category/*)", "Product (/product/*)", 72_100),
        ("Category (/category/*)", "Filter (/filter/*)", 41_600),
        ("Filter (/filter/*)", "Product (/product/*)", 48_900),
        ("Product (/product/*)", "Cart (/cart/*)", 26_400),
        ("Product (/product/*)", "Exit", 69_200),
        ("Cart (/cart/*)", "Checkout (/checkout)", 14_800),
    ], columns=["source_page", "target_page", "transitions"])
    transitions.to_csv(DATA_DIR / "top_transitions.csv", index=False)

    # 14. bot_model_metrics.csv
    bot_metrics = pd.DataFrame([
        ("Logistic Regression (Baseline)", 0.894, 0.782, 0.846, 0.813, 0.938, 0.809),
        ("Random Forest (Tuned)", 0.952, 0.914, 0.908, 0.911, 0.984, 0.907),
    ], columns=[
        "model", "accuracy", "precision", "recall", "f1", "roc_auc", "cv_f1_5fold"
    ])
    bot_metrics.to_csv(DATA_DIR / "bot_model_metrics.csv", index=False)

    # 15. feature_importance_bot.csv
    feat_imp = pd.DataFrame([
        ("req_per_hour", 0.248, 1.84),
        ("hit_robots", 0.182, 2.31),
        ("pct_empty_ref", 0.146, 1.42),
        ("unique_url_ratio", 0.124, 1.19),
        ("pct_404", 0.098, 0.96),
        ("n_requests", 0.076, 0.88),
        ("active_hours", 0.054, 0.74),
        ("pct_head", 0.036, 1.12),
        ("pct_static", 0.022, -0.65),
        ("avg_bytes", 0.014, -0.31),
    ], columns=["feature", "importance", "lr_coefficient"])
    feat_imp.to_csv(DATA_DIR / "feature_importance_bot.csv", index=False)

    # 16. page_clusters.csv
    page_clusters = pd.DataFrame([
        ("/product/{id}", 0, "High-Value Organic Pages", 482_000, 94_200, 0.021, 0.034, 0.19, 0.44, 148_000, 2.1, 1.4),
        ("/category/{id}", 0, "High-Value Organic Pages", 318_000, 68_400, 0.018, 0.052, 0.22, 0.39, 162_000, 1.8, 1.1),
        ("/brand/{id}", 0, "High-Value Organic Pages", 142_000, 34_100, 0.024, 0.041, 0.25, 0.35, 139_000, 1.5, 0.8),
        ("/filter/price-{id}-{id}", 1, "Bot-Heavy Filter & Scan URLs", 264_000, 4_120, 0.084, 0.112, 0.78, 0.04, 62_000, -1.9, 1.7),
        ("/filter/color-{id}", 1, "Bot-Heavy Filter & Scan URLs", 189_000, 3_480, 0.079, 0.095, 0.81, 0.03, 58_000, -2.2, 1.5),
        ("/search", 1, "Bot-Heavy Filter & Scan URLs", 215_000, 12_900, 0.062, 0.048, 0.69, 0.06, 74_000, -1.4, 1.2),
        ("/product/legacy-{id}", 2, "Error-Prone Legacy Pages", 68_400, 14_200, 0.462, 0.240, 0.38, 0.29, 44_000, -0.4, -2.1),
        ("/archive/{id}", 2, "Error-Prone Legacy Pages", 41_200, 8_900, 0.518, 0.190, 0.44, 0.22, 39_000, -0.7, -2.4),
        ("/compare/{id}", 3, "Heavy Media & Asset Pages", 84_500, 22_400, 0.031, 0.028, 0.26, 0.18, 1_380_000, 0.9, -1.3),
        ("/gallery/{id}", 3, "Heavy Media & Asset Pages", 61_900, 18_100, 0.025, 0.019, 0.21, 0.14, 1_640_000, 1.2, -1.6),
    ], columns=[
        "path_template", "cluster", "cluster_name", "hits", "unique_ips",
        "error_rate", "redirect_rate", "bot_share", "search_share",
        "avg_bytes", "pca_1", "pca_2"
    ])
    page_clusters.to_csv(DATA_DIR / "page_clusters.csv", index=False)

    # 17. error_model_metrics.csv (Anoushey's error-request classifier)
    error_metrics = pd.DataFrame([
        ("Logistic Regression", 0.871, 0.742, 0.798, 0.769, 0.904),
        ("Random Forest", 0.928, 0.864, 0.851, 0.857, 0.959),
    ], columns=["model", "accuracy", "precision", "recall", "f1", "roc_auc"])
    error_metrics.to_csv(DATA_DIR / "error_model_metrics.csv", index=False)

    # 18. seo_action_list.csv
    actions = pd.DataFrame([
        (1, "Broken link (404)", "/product/samsung-galaxy-s8-plus-64gb",
         "18,420 hits (4,110 unique IPs), 76% human, top referrer: search",
         "Add 301 redirect to active Samsung Galaxy S-series category/replacement page",
         "High", "Low", "Developer"),
        (2, "Crawl-budget waste", "Googlebot & AhrefsBot on /filter/*",
         "27.4% of Googlebot & 44.5% of AhrefsBot requests hit query/filter URLs",
         "Disallow parameterized /filter/* URLs in robots.txt and enforce canonical tags",
         "High", "Low", "SEO team"),
        (3, "Broken link (404)", "/filter/brand-nokia-lumia",
         "14,890 hits (2,980 unique IPs), top referrer: internal",
         "Remove or update broken internal navigation links pointing to discontinued brand filter",
         "High", "Low", "Developer"),
        (4, "Server errors", "/search?q=iphone (HTTP 500)",
         "4,820 HTTP 500 responses during peak traffic hours",
         "Optimize search query caching and add timeout fallback on search microservice",
         "High", "Medium", "Developer"),
        (5, "Disguised/aggressive bots", "185.143.223.41 & top 6 disguised IPs",
         "75,070 total requests at 152–412 req/hr with >0.85 bot probability under browser UAs",
         "Apply WAF rate-limiting/CAPTCHA and exclude flagged IPs from human KPI reporting",
         "High", "Medium", "Developer"),
        (6, "Redirect-heavy URLs", "/category/mobile & /product/14289",
         "80,300 combined 301 redirects (38–44% bot share)",
         "Update internal menu/sitemap links directly to final canonical URLs to eliminate chains",
         "Medium", "Low", "Developer"),
        (7, "Heavy pages", "/image/banner/winter-sale-hero.png",
         "94,200 hits with p95 response size of 2.45 MB",
         "Convert hero banners to compressed WebP/AVIF and enable lazy loading below the fold",
         "Medium", "Low", "Developer"),
        (8, "Low-value page clusters", "Cluster 1: Bot-Heavy Filter & Scan URLs",
         "453,000+ hits across /filter/* templates with ~80% bot share and <4% search share",
         "Add meta noindex,follow on faceted filter pages and prune from XML sitemaps",
         "Medium", "Medium", "SEO team"),
        (9, "High-value pages", "Cluster 0: /product/{id} & /category/{id}",
         "800,000+ hits with 39–44% organic search share and low error rate (<2.1%)",
         "Strengthen internal cross-linking, structured Product schema markup, and CDN edge caching",
         "High", "Medium", "Content team"),
        (10, "Broken link (404)", "/wp-login.php & /.env",
         "13,730 hits from 142 IPs (99–100% automated vulnerability scanners)",
         "Ignore for SEO; block scanner IP ranges at edge firewall/fail2ban",
         "Low", "Low", "Developer"),
    ], columns=[
        "priority", "issue_type", "target", "evidence",
        "recommended_action", "impact", "effort", "owner"
    ])
    actions.to_csv(DATA_DIR / "seo_action_list.csv", index=False)
    print(f"Generated 18 dummy CSV tables in: {DATA_DIR}")


if __name__ == "__main__":
    main()
