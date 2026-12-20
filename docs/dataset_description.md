# Dataset description

## 1\. Source

|Item|Details|
|-|-|
|Name|`apache\_logs` – sample Apache web-server access log|
|Provider|Elastic, public `examples` repository on GitHub (folder *Common Data Formats → apache\_logs*)|
|Link|https://github.com/elastic/examples/tree/master/Common%20Data%20Formats/apache\_logs|
|Licence / terms|Apache License 2.0 (repository `elastic/examples`)|
|Status of the repository|Archived (read-only) by Elastic on 10 January 2025; the file is still publicly downloadable|
|Downloaded|10 December 2026, saved as `data/raw/apache\_logs.txt` (this raw file is not committed to GitHub)|

## 2\. Summary

|Item|Value|
|-|-|
|Format|Apache **Combined Log Format** (client IP, time, request, status, bytes, referrer, user-agent)|
|File size|2,370,789 bytes (about 2.3 MB)|
|Lines|10,000 requests|
|Website|semicomplete.com (technical blog and presentation site; found from the referrers)|
|Period|about 3.5 days (83 hours) in May 2015: from Sunday 17 May 2015, 10:05:00 to Wednesday 20 May 2015, 21:05:59 (server time, UTC+0000); the lines of the file are not in strict time order|
|Raw fields|9 after parsing (ip, method, url, protocol, status, bytes, referrer, user\_agent, timestamp)|
|Columns after cleaning|31 (9 raw + 19 created in notebook 01 + `log\_bytes`, `is\_outlier\_bytes`, `is\_heavy\_ip` from notebook 02)|
|Rows after cleaning|9,981 (19 exact duplicate rows removed)|
|Shared file|`data/sample/logs\_clean.csv`|

The course template asks for at least 10,000 rows and at least 8 columns from a public source. The raw file has exactly 10,000 requests and 9 raw fields.

## 3\. Raw fields

|Field|Meaning|
|-|-|
|ip|Client IP address (pseudonymous visitor identifier)|
|timestamp|Date and time of the request|
|method, url, protocol|HTTP method, requested URL (with query string), HTTP version|
|status|HTTP status code (200, 301, 304, 404, 500 …)|
|bytes|Size of the response in bytes (`-` means none; stored as 0)|
|referrer|Page that linked to the request (`-` means a direct visit)|
|user\_agent|Browser or crawler identification string|

The columns created from them (path, section, status class, file extension, referrer type, bot name, device, browser, operating system, hour and so on) are listed in the data contract in the project documents and in `docs/data\_dictionary.md`.

## 4\. Data quality findings

* One request (line 8899, a Googlebot request) is cut off in the source file: the closing quote of the user-agent is missing. The parser accepts a missing closing quote, so all 10,000 lines are used.
* 19 rows are exact duplicates (all columns identical) and were removed during cleaning. Identical requests within one second can be genuine, so this decision is documented in notebook 01.
* 4,058 requests (40.7%) have no referrer (direct visits). 5,037 requests come from pages of semicomplete.com itself (`internal`).
* About 14% of requests (1,419) come from crawlers, identified by their user-agent.
* 220 requests (2.2%) are errors (status 400 or higher); 213 of them are 404 responses.

## 5\. Limitations

* **No response time.** The Combined Log Format has no time-taken field, so response size (`bytes`) is used as the proxy for heavy or slow pages.
* **Short period.** Only about four days, so no weekly or monthly trends and no forecasting.
* **One website.** It is a technical blog and presentation site, not a shop; recommendations refer to a content site.
* **Small size.** The pipeline (chunked parser, Parquet files) is written to scale, but this file is small.

## 6\. Why this dataset

A larger e-commerce access log (Zanbil.ir on Harvard Dataverse) was considered first, but its download was restricted. The `apache\_logs` file is public, contains all fields needed for SEO analysis (status, URL, referrer, user-agent) and meets the minimum size of the course template.

## 7\. Privacy

The file contains IP addresses of website visitors. They are treated as pseudonymous identifiers; the analysis looks only at traffic patterns and does not try to identify any person. No other personal data is present.

