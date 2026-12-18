"""src/features.py - derive SEO-relevant columns from parsed log rows."""
import re
from urllib.parse import urlsplit, unquote
import pandas as pd

BOT_RE = re.compile(r"(bot|crawl|spider|slurp|bingpreview|facebookexternalhit|"
                    r"ahrefs|semrush|mj12|yandex|baidu|duckduck)", re.I)
BOT_NAMES = {"googlebot": "Googlebot", "bingbot": "Bingbot", "ahrefsbot": "AhrefsBot",
             "semrushbot": "SemrushBot", "mj12bot": "MJ12bot", "yandex": "YandexBot",
             "baidu": "Baiduspider"}
SEARCH = ("google.", "bing.", "yahoo.", "duckduckgo.", "yandex.", "baidu.")
SOCIAL = ("facebook.", "instagram.", "t.co", "twitter.", "linkedin.", "telegram.")
STATIC = {"css", "js", "png", "jpg", "jpeg", "gif", "svg", "ico", "woff", "woff2",
          "ttf", "webp", "map"}


def bot_name(ua):
    low = ua.lower()
    for key, name in BOT_NAMES.items():
        if key in low:
            return name
    return "Other bot" if BOT_RE.search(ua) else "Human"


def device(ua):
    if BOT_RE.search(ua):
        return "bot"
    if re.search(r"ipad|tablet", ua, re.I):
        return "tablet"
    return "mobile" if re.search(r"mobi|android|iphone", ua, re.I) else "desktop"


def browser(ua):
    for pat, name in [(r"edg", "Edge"), (r"opr|opera", "Opera"),
                      (r"firefox", "Firefox"), (r"chrome|crios", "Chrome"),
                      (r"safari", "Safari")]:
        if re.search(pat, ua, re.I):
            return name
    return "Other"


def os_name(ua):
    for pat, name in [(r"android", "Android"), (r"iphone|ipad|ios", "iOS"),
                      (r"windows", "Windows"), (r"mac os|macintosh", "macOS"),
                      (r"linux", "Linux")]:
        if re.search(pat, ua, re.I):
            return name
    return "Other"


# Fill this in notebook 01 after you see the most common referrer domains,
# e.g. features.OWN_DOMAINS = ["example.com"]  (the site that owns the log).
OWN_DOMAINS = []


def ref_type(domain):
    if domain == "":
        return "direct"
    if any(o in domain for o in OWN_DOMAINS):
        return "internal"
    if any(s in domain for s in SEARCH):
        return "search"
    return "social" if any(s in domain for s in SOCIAL) else "other"


def add_features(df):
    parts = df["url"].str.split("?", n=1, expand=True)
    df["path"] = parts[0]
    df["query"] = parts[1].fillna("") if 1 in parts.columns else ""
    df["path_decoded"] = df["path"].map(unquote)
    df["path_template"] = df["path"].str.replace(r"/\d+(?=/|$)", "/{id}", regex=True)
    df["section"] = "/" + df["path"].str.split("/").str[1].fillna("")
    df["status_class"] = (df["status"] // 100).astype(str) + "xx"
    ext = df["path"].str.extract(r"\.([A-Za-z0-9]{2,5})$")[0]
    df["ext"] = ext.str.lower().fillna("none")
    df["is_static"] = df["ext"].isin(STATIC)
    df["referrer_domain"] = df["referrer"].map(
        lambda r: urlsplit(r).netloc.lower() if r not in ("-", "") else "")
    df["referrer_type"] = df["referrer_domain"].map(ref_type)
    df["bot_name"] = df["user_agent"].map(bot_name)
    df["is_bot"] = df["bot_name"] != "Human"
    df["device_type"] = df["user_agent"].map(device)
    df["browser"] = df["user_agent"].map(browser)
    df["os"] = df["user_agent"].map(os_name)
    ts = df["timestamp"]
    df["date"], df["hour"] = ts.dt.date, ts.dt.hour
    df["day_of_week"] = ts.dt.day_name()
    df["is_weekend"] = ts.dt.dayofweek >= 5
    return df
