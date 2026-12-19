# Consolidated Report Evidence Pack — Group 13 (Muhammad Jalal)
Ready for drafting `report/05_modeling_dashboard_recommendations.docx`.

## Headline Dataset & Session KPIs (`semicomplete.com`)
- **Total clean rows:** `9,981`
- **Date range:** `2015-05-17 10:05:00` to `2015-05-20 21:05:59`
- **Unique IPs:** `1,753`
- **Bot request share:** `14.22%`
- **4xx / 5xx request shares:** `2.17%` / `0.03%`

| total_sessions | avg_pages_per_session | avg_session_duration_sec | bounce_rate | human_bounce_rate | bot_bounce_rate |
| --- | --- | --- | --- | --- | --- |
| 2466 | 1.86 | 8.6 | 0.6902 | 0.7116 | 0.6184 |

---
# Section Summary — 04 Bot Detection Model
- **Dataset:** `9981` rows, `1753` unique IPs (`2015-05-17 10:05:00` to `2015-05-20 21:05:59`)
- **Modeling cohort (`n_requests >= 3`):** `749` active IPs
- **Class balance:**
| is_bot | count | share_pct |
| --- | --- | --- |
| 0 | 688 | 91.86 |
| 1 | 61 | 8.14 |
- **Best Random Forest params:** `{'model__max_depth': None, 'model__min_samples_leaf': 1, 'model__n_estimators': 100}`
- **CV folds:** `5-fold StratifiedKFold`

## Model Comparison Table
| model | accuracy | precision | recall | f1 | roc_auc | cv_f1_5fold | cv_f1_std | cv_auc_5fold |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dummy Baseline (Most Frequent) | 0.92 | 0.0 | 0.0 | 0.0 | 0.5 | 0.0 | 0.0 | 0.5 |
| Logistic Regression (Balanced) | 0.9333 | 0.55 | 0.9167 | 0.6875 | 0.9082 | 0.7299 | 0.0621 | 0.9658 |
| Random Forest (Tuned) | 0.96 | 0.875 | 0.5833 | 0.7 | 0.9891 | 0.8024 | 0.0395 | 0.9796 |
| Gradient Boosting | 0.98 | 0.9091 | 0.8333 | 0.8696 | 0.9855 | 0.8257 | 0.0854 | 0.9763 |
| SVM - RBF (Balanced) | 0.9267 | 0.5263 | 0.8333 | 0.6452 | 0.9746 | 0.6933 | 0.0105 | 0.9632 |

## Top Behavioral Predictors
| feature | importance | lr_coefficient |
| --- | --- | --- |
| req_per_hour | 0.2718 | -2.4193 |
| pct_static | 0.251 | -1.6296 |
| hit_robots | 0.1074 | 0.7953 |
| active_hours | 0.096 | 0.394 |
| pct_empty_ref | 0.089 | 0.5999 |
| avg_bytes | 0.0707 | -0.3824 |
| unique_url_ratio | 0.0698 | 1.4581 |
| n_requests | 0.0352 | -0.7725 |
| pct_404 | 0.0078 | -0.4653 |
| pct_head | 0.0012 | -0.223 |

## Disguised Bot Check (`bot_probability > 0.80`)
- **Flagged IPs:** `0`
| ip | n_requests | bot_probability | oof_bot_probability | pct_404 | req_per_hour | pct_empty_ref | hit_robots | unique_url_ratio | claimed_browser |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 208.115.111.72 | 83.0 | 0.75 | 0.86 | 0.0 | 1.0777160211070755 | 1.0 | 1.0 | 0.7951807228915663 | Other / Other |
| 208.43.252.200 | 42.0 | 0.47 | 0.51 | 0.0 | 2.4685714285714284 | 1.0 | 1.0 | 0.9047619047619048 | Chrome / Windows |
| 66.249.81.20 | 4.0 | 0.41 | 0.51 | 0.0 | 0.19043840507835746 | 1.0 | 0.0 | 0.75 | Chrome / Windows |
| 103.245.44.13 | 4.0 | 0.36 | 0.72 | 0.0 | 0.16664159327878905 | 1.0 | 1.0 | 0.75 | Other / Other |
| 208.43.251.181 | 32.0 | 0.3 | 0.71 | 0.03125 | 1.230243485689876 | 1.0 | 1.0 | 0.875 | Chrome / Windows |
| 216.14.102.16 | 9.0 | 0.3 | 0.31 | 0.0 | 0.1406286622047449 | 1.0 | 0.0 | 0.7777777777777778 | Other / Other |
| 208.43.255.27 | 7.0 | 0.3 | 0.22 | 0.0 | 6.913580246913581 | 1.0 | 1.0 | 0.8571428571428571 | Chrome / Windows |
| 208.43.255.28 | 7.0 | 0.25 | 0.55 | 0.0 | 3.4734665747760163 | 1.0 | 1.0 | 0.8571428571428571 | Chrome / Windows |
| 208.115.113.88 | 74.0 | 0.24 | 0.52 | 0.02702702702702703 | 1.3211009174311927 | 1.0 | 1.0 | 0.7972972972972973 | Other / Other |
| 119.147.146.189 | 3.0 | 0.2 | 0.8 | 0.0 | 0.07691321625432636 | 1.0 | 0.0 | 1.0 | Other / Windows |

## Headline Human Traffic Impact
| cohort | requests | unique_ips | pct_404 | pct_static | single_hit_ip_rate_pct |
| --- | --- | --- | --- | --- | --- |
| Rule-based Human (incl. disguised bots) | 8562 | 1549 | 2.14 | 62.15 | 37.77 |
| Filtered Human (excl. disguised bots) | 8562 | 1549 | 2.14 | 62.15 | 37.77 |

> **Report Caveat:** Shared campus/office/carrier NAT IPs can resemble automated request rates; high probability indicates *bot-like behavior*, not proof of malice.


---
# Section Summary — 05 Page Clustering & SEO Actions
- **Pages clustered:** `112` non-static `path_decoded` URLs (`min_hits=5`)
- **Selected k:** `6` (`k_range=[2, 3, 4, 5, 6]`)

## Optimal k Selection Metrics
| k | inertia | silhouette | stability_ari | min_cluster_size | agg_silhouette |
| --- | --- | --- | --- | --- | --- |
| 2 | 616.19 | 0.2722 | 1.0 | 24 | 0.3678 |
| 3 | 482.01 | 0.3254 | 0.7883 | 14 | 0.3932 |
| 4 | 352.08 | 0.3917 | 1.0 | 6 | 0.3568 |
| 5 | 285.11 | 0.3823 | 1.0 | 6 | 0.3806 |
| 6 | 224.75 | 0.4175 | 0.9339 | 6 | 0.399 |

## Cluster Profiles (Original Units)
| cluster | hits | unique_ips | avg_bytes | error_rate | redirect_rate | bot_share | search_share | page_count | cluster_name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 7.786 | 7.357 | 331.526 | 0.0 | 1.0 | 0.312 | 0.0 | 14 | Redirect-Heavy Legacy URLs |
| 1 | 13.094 | 8.189 | 1358676.189 | 0.0 | 0.04 | 0.195 | 0.042 | 53 | Heavy Download / Media Pages |
| 2 | 7.273 | 4.091 | 420976.749 | 0.0 | 0.0 | 0.873 | 0.018 | 11 | Heavy Download / Media Pages (2) |
| 3 | 136.688 | 70.25 | 20581.223 | 0.0 | 0.018 | 0.102 | 0.214 | 16 | High-Value Organic Articles |
| 4 | 12.25 | 8.833 | 61496.266 | 0.0 | 0.016 | 0.186 | 0.558 | 12 | High-Value Organic Articles (2) |
| 5 | 16.0 | 6.167 | 1559.833 | 1.0 | 0.0 | 0.0 | 0.0 | 6 | Error-Prone / Broken URLs |

## Top 15 Prioritized SEO Actions
| priority | issue_type | target | evidence | recommended_action | impact | effort | owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | High-value pages | Cluster: High-Value Organic Articles | 16 pages, 2187 hits, 21% avg search share | Deepen technical content, strengthen internal cross-linking, and protect page speed | High | Medium | Content team |
| 2 | Heavy pages | /misc/sample.log | 24 hits, p95 response size 51.79 MB (proxy for load weight) | Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching | High | Medium | Developer |
| 3 | Heavy pages | /files/logstash/logstash-1.1.0-monolithic.jar | 17 hits, p95 response size 39.03 MB (proxy for load weight) | Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching | High | Medium | Developer |
| 4 | Crawl-budget waste | Googlebot crawl mix | 29.3% of 543 requests hit query/static/404 URLs | Disallow non-essential query paths in robots.txt, add canonical tags, fix 404s | High | Low | SEO team / Developer |
| 5 | High-value pages | Cluster: High-Value Organic Articles (2) | 12 pages, 147 hits, 56% avg search share | Deepen technical content, strengthen internal cross-linking, and protect page speed | Medium | Medium | Content team |
| 6 | Broken link (404) | /files/logstash/logstash-1.3.2-monolithic.jar | 61 hits, 2 IPs, 0% bot, ref: direct | Review: restore the page or return 410 Gone | Medium | Low | Developer / Content |
| 7 | Low-value page clusters | Cluster: Heavy Download / Media Pages (2) | 11 pages, 80 hits, 87% avg bot share | Add noindex on thin utility pages, prune internal links, or consolidate URLs | Medium | Medium | SEO / Content team |
| 8 | Heavy pages | /presentations/logstash-blah/images/office-space-printer-beat-down-gif.gif | 10 hits, p95 response size 6.14 MB (proxy for load weight) | Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching | Medium | Medium | Developer |
| 9 | Heavy pages | /files/lumberjack/lumberjack-0.3.0.exe | 13 hits, p95 response size 4.18 MB (proxy for load weight) | Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching | Medium | Medium | Developer |
| 10 | Broken link (404) | /presentations/logstash-puppetconf-2012/images/office-space-printer-beat-down-gif.gif | 32 hits, 27 IPs, 6% bot, ref: internal | Fix the broken internal link on the referring article/page | Medium | Low | Developer / Content |
| 11 | Heavy pages | /presentations/logstash-scale11x/images/tiered-outputs-to-inputs-redis.jpg | 8 hits, p95 response size 2.64 MB (proxy for load weight) | Compress large media/presentation assets, minify CSS/JS, enable gzip/CDN caching | Medium | Medium | Developer |
| 12 | Redirect-heavy URLs | /projects/xdotool | 21 HTTP 301 hits (5% bot) | Update internal links and sitemaps directly to the final destination URL | Medium | Low | Developer |
| 13 | Redirect-heavy URLs | /style2.css | 14 HTTP 304 hits (0% bot) | Update internal links and sitemaps directly to the final destination URL | Low | Low | Developer |
| 14 | Redirect-heavy URLs | /presentations/logstash-scale11x/images/ahhh___rage_face_by_samusmmx-d5g5zap.png | 12 HTTP 304 hits (0% bot) | Update internal links and sitemaps directly to the final destination URL | Low | Low | Developer |
| 15 | Redirect-heavy URLs | /files/xdotool/docs | 11 HTTP 301 hits (0% bot) | Update internal links and sitemaps directly to the final destination URL | Low | Low | Developer |

## Future Work Note (No Traffic Forecast)
Traffic forecasting is intentionally excluded because `logs_clean.csv` spans only ~4 days (~90 hourly observations), which is insufficient to learn weekly seasonality without memorizing noise. On multi-week production logs, we recommend a chronological train/test split with seasonal baseline comparison.

