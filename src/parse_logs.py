"""src/parse_logs.py - parse Apache/Nginx *combined* access logs into a DataFrame."""
import re
import sys
import pandas as pd

LOG_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<url>\S+)(?: (?P<protocol>HTTP/[\d.]+))?" '
    r'(?P<status>\d{3}) (?P<bytes>\d+|-) '
    r'"(?P<referrer>[^"]*)" "(?P<user_agent>[^"\n]*)"?'
)


def parse_file(path, chunk_size=200_000, max_lines=None):
    """Yield DataFrames of parsed lines; prints how many lines failed to parse."""
    rows, bad, n = [], 0, 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LOG_RE.match(line)
            if m:
                rows.append(m.groupdict())
            else:
                bad += 1
            n += 1
            if len(rows) >= chunk_size:
                yield pd.DataFrame(rows)
                rows = []
            if max_lines and n >= max_lines:
                break
    if rows:
        yield pd.DataFrame(rows)
    print(f"lines read: {n:,} | unparseable: {bad:,}", file=sys.stderr)


def to_frame(path, **kwargs):
    df = pd.concat(parse_file(path, **kwargs), ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["ts"], format="%d/%b/%Y:%H:%M:%S %z",
                                     errors="coerce").dt.tz_localize(None)
    df["status"] = df["status"].astype("int16")
    df["bytes"] = pd.to_numeric(df["bytes"].replace("-", "0"),
                                errors="coerce").fillna(0).astype("int64")
    return df.drop(columns="ts")


if __name__ == "__main__":
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    out = to_frame(sys.argv[1], max_lines=limit)
    out.to_parquet("data/processed/logs_parsed.parquet", index=False)  # run from the repo root
    print(out.shape)
