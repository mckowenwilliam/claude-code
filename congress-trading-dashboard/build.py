#!/usr/bin/env python3
"""Build the Congress trading dashboard.

Fetches STOCK Act disclosure data (kadoa-org/congress-trading-monitor, MIT)
and the sitting-member roster (unitedstates/congress-legislators), filters
trades to current members of Congress, computes the analysis, and renders
a self-contained index.html from template.html.

Stdlib only. Usage:  python3 build.py
Downloads are cached in .cache/ so re-runs are cheap.
"""

import json
import os
import re
import statistics
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
KADOA = "https://raw.githubusercontent.com/kadoa-org/congress-trading-monitor/main/public/data"
LEGISLATORS = "https://raw.githubusercontent.com/unitedstates/congress-legislators/gh-pages/legislators-current.json"

# Filers whose records carry no photo/bioguide id and need a manual match.
# senate_a_mitchell (1 trade, ~$8k) is ambiguous and intentionally skipped.
MANUAL_BIOGUIDE = {"senate_mmichael_rounds": "R000605"}  # Sen. Mike Rounds (R-SD)

MIN_SCORED_BUYS_MEMBER = 10
MIN_SCORED_BUYS_TICKER = 5
MIN_MEMBERS_TICKER = 3


def fetch(url, cache_name, refresh=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, cache_name)
    if not refresh and os.path.exists(path):
        with open(path, "rb") as f:
            return json.load(f)
    with urllib.request.urlopen(url, timeout=60) as r:
        raw = r.read()
    with open(path, "wb") as f:
        f.write(raw)
    return json.loads(raw)


def bioguide_from_photo(filer):
    m = re.search(r"/congress/\d+x\d+/([A-Z]\d{6})\.", filer.get("photo_url") or "")
    return m.group(1) if m else MANUAL_BIOGUIDE.get(filer["id"])


def amount_mid(t):
    lo, hi = t.get("amount_range_low"), t.get("amount_range_high")
    if lo and hi:
        return (lo + hi) / 2
    return lo or 0


def is_buy(t):
    return (t.get("transaction_type") or "").startswith("Purchase")


def is_sale(t):
    return (t.get("transaction_type") or "").startswith("Sale")


def member_identity(leg):
    term = leg["terms"][-1]
    party = {"Democrat": "D", "Republican": "R"}.get(term.get("party"), "I")
    chamber = "senate" if term["type"] == "sen" else "house"
    return {
        "name": leg["name"].get("official_full")
        or f"{leg['name']['first']} {leg['name']['last']}",
        "party": party,
        "chamber": chamber,
        "state": term["state"],
        "bioguide": leg["id"]["bioguide"],
    }


def load_sitting_trades(refresh=False):
    """Return {bioguide: {"member": identity, "trades": [...]}} for sitting members."""
    legislators = fetch(LEGISLATORS, "legislators-current.json", refresh)
    by_bio = {m["id"]["bioguide"]: m for m in legislators}
    filers = fetch(f"{KADOA}/filers.json", "filers.json", refresh)
    congress = [f for f in filers if f["branch"] == "congress"]

    sitting = []  # (filer, bioguide) — a member can have house_ and senate_ filer ids
    for f in congress:
        b = bioguide_from_photo(f)
        if b and b in by_bio:
            sitting.append((f, b))
    print(f"congress filers: {len(congress)}, matched to sitting members: {len(sitting)}")

    def get_filer(args):
        f, b = args
        d = fetch(f"{KADOA}/filer/{f['id']}.json", f"filer_{f['id']}.json", refresh)
        return b, d["trades"]

    members = {}
    with ThreadPoolExecutor(16) as ex:
        for b, trades in ex.map(get_filer, sitting):
            entry = members.setdefault(
                b, {"member": member_identity(by_bio[b]), "trades": []}
            )
            entry["trades"] += trades
    return members, len(legislators)


def common_asset_name(rows):
    """Most frequent asset_name among a ticker's trades (filings often carry
    broker/account noise in the name; the mode is the clean one)."""
    from collections import Counter
    names = [t.get("asset_name").strip() for t, _ in rows if t.get("asset_name")]
    if not names:
        return ""
    return Counter(names).most_common(1)[0][0]


def scored_buys(trades):
    return [t for t in trades if is_buy(t) and t.get("ret_since") is not None]


def trade_brief(t, m):
    return {
        "name": m["name"],
        "party": m["party"],
        "chamber": m["chamber"],
        "state": m["state"],
        "ticker": t.get("ticker"),
        "asset": t.get("asset_name"),
        "type": t.get("transaction_type"),
        "amount": t.get("amount_range_label"),
        "mid": amount_mid(t),
        "owner": t.get("owner"),
        "date": t.get("transaction_date"),
        "filed": t.get("filing_date"),
        "days_to_file": t.get("days_to_file"),
        "late": bool(t.get("is_late")),
        "doc_url": t.get("doc_url"),
    }


def build_analysis(members, sitting_total):
    all_rows = [
        (t, e["member"])
        for e in members.values()
        for t in e["trades"]
        if t.get("transaction_date")
    ]
    data_through = max(t["transaction_date"] for t, _ in all_rows)
    filings_through = max(t["filing_date"] for t, _ in all_rows if t.get("filing_date"))
    ref = datetime.strptime(data_through, "%Y-%m-%d").date()

    total_trades = len(all_rows)
    est_volume = sum(amount_mid(t) for t, _ in all_rows)
    late = sum(1 for t, _ in all_rows if t.get("is_late"))
    n_scored = sum(1 for t, _ in all_rows if is_buy(t) and t.get("ret_since") is not None)

    # ---- member performance leaderboard ------------------------------------
    member_rows = []
    for e in members.values():
        m, trades = e["member"], e["trades"]
        sb = [t for t in scored_buys(trades) if t.get("excess_since") is not None]
        if len(sb) < MIN_SCORED_BUYS_MEMBER:
            continue
        w = sum(amount_mid(t) for t in sb) or 1
        member_rows.append({
            **m,
            "scored_buys": len(sb),
            "trades": len(trades),
            "buys": sum(1 for t in trades if is_buy(t)),
            "sells": sum(1 for t in trades if is_sale(t)),
            "est_volume": round(sum(amount_mid(t) for t in trades)),
            "avg_ret": round(statistics.mean(t["ret_since"] for t in sb), 1),
            "avg_excess": round(statistics.mean(t["excess_since"] for t in sb), 1),
            "w_excess": round(sum(t["excess_since"] * amount_mid(t) for t in sb) / w, 1),
        })
    member_rows.sort(key=lambda r: -r["w_excess"])

    # ---- ticker performance -------------------------------------------------
    by_ticker = defaultdict(list)
    for t, m in all_rows:
        if (
            is_buy(t)
            and t.get("ret_since") is not None
            and t.get("excess_since") is not None
            and t.get("ticker")
            and t.get("asset_type") not in ("Stock Option", "OP")
        ):
            by_ticker[t["ticker"]].append((t, m))
    ticker_rows = []
    for ticker, rows in by_ticker.items():
        holders = {m["bioguide"] for _, m in rows}
        if len(rows) < MIN_SCORED_BUYS_TICKER or len(holders) < MIN_MEMBERS_TICKER:
            continue
        holds = [
            (ref - datetime.strptime(t["transaction_date"], "%Y-%m-%d").date()).days
            for t, _ in rows
        ]
        ticker_rows.append({
            "ticker": ticker,
            "asset": common_asset_name(rows),
            "scored_buys": len(rows),
            "members": len(holders),
            "est_volume": round(sum(amount_mid(t) for t, _ in rows)),
            "avg_ret": round(statistics.mean(t["ret_since"] for t, _ in rows), 1),
            "avg_excess": round(statistics.mean(t["excess_since"] for t, _ in rows), 1),
            "median_hold_days": int(statistics.median(holds)),
        })
    ticker_rows.sort(key=lambda r: -r["avg_excess"])

    # ---- monthly activity (trailing 24 full months) -------------------------
    monthly = {}
    start = (ref.replace(day=1) - timedelta(days=23 * 31)).replace(day=1)
    for t, _ in all_rows:
        d = datetime.strptime(t["transaction_date"], "%Y-%m-%d").date()
        if d < start:
            continue
        key = d.strftime("%Y-%m")
        mrec = monthly.setdefault(key, {"month": key, "trades": 0, "buys": 0, "sells": 0, "volume": 0})
        mrec["trades"] += 1
        mrec["buys"] += 1 if is_buy(t) else 0
        mrec["sells"] += 1 if is_sale(t) else 0
        mrec["volume"] += amount_mid(t)
    monthly_rows = [
        {**v, "volume": round(v["volume"])} for k, v in sorted(monthly.items())
    ][-24:]

    # ---- noteworthy: largest trades in the last 90 days ----------------------
    recent_cut = (ref - timedelta(days=90)).isoformat()
    recent = [(t, m) for t, m in all_rows if t["transaction_date"] >= recent_cut]
    largest_recent = [
        trade_brief(t, m)
        for t, m in sorted(recent, key=lambda x: -amount_mid(x[0]))[:12]
    ]

    # ---- noteworthy: worst STOCK Act late filings ----------------------------
    late_rows = sorted(
        (x for x in all_rows if x[0].get("is_late") and x[0].get("days_to_file")),
        key=lambda x: -x[0]["days_to_file"],
    )
    late_filings = [trade_brief(t, m) for t, m in late_rows[:10]]

    # ---- noteworthy: consensus buys (last 180 days) --------------------------
    cons_cut = (ref - timedelta(days=180)).isoformat()
    cons = defaultdict(list)
    for t, m in all_rows:
        if is_buy(t) and t.get("ticker") and t["transaction_date"] >= cons_cut:
            cons[t["ticker"]].append((t, m))
    consensus = []
    for ticker, rows in cons.items():
        holders = {m["bioguide"]: m["party"] for _, m in rows}
        if len(holders) < 3:
            continue
        consensus.append({
            "ticker": ticker,
            "asset": common_asset_name(rows),
            "members": len(holders),
            "trades": len(rows),
            "est_volume": round(sum(amount_mid(t) for t, _ in rows)),
            "d": sum(1 for p in holders.values() if p == "D"),
            "r": sum(1 for p in holders.values() if p == "R"),
            "i": sum(1 for p in holders.values() if p == "I"),
        })
    consensus.sort(key=lambda r: (-r["members"], -r["trades"]))
    consensus = consensus[:10]

    # ---- noteworthy: most active traders (last 90 days) ----------------------
    active = []
    for e in members.values():
        rt = [t for t in e["trades"] if (t.get("transaction_date") or "") >= recent_cut]
        if not rt:
            continue
        active.append({
            **e["member"],
            "trades": len(rt),
            "buys": sum(1 for t in rt if is_buy(t)),
            "sells": sum(1 for t in rt if is_sale(t)),
            "est_volume": round(sum(amount_mid(t) for t in rt)),
        })
    active.sort(key=lambda r: -r["trades"])
    active = active[:10]

    return {
        "meta": {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "data_through": data_through,
            "filings_through": filings_through,
            "sitting_total": sitting_total,
            "members_trading": len(members),
            "total_trades": total_trades,
            "est_volume": round(est_volume),
            "late_count": late,
            "late_pct": round(100 * late / total_trades, 1),
            "scored_buys": n_scored,
            "min_scored_buys_member": MIN_SCORED_BUYS_MEMBER,
            "min_scored_buys_ticker": MIN_SCORED_BUYS_TICKER,
            "min_members_ticker": MIN_MEMBERS_TICKER,
        },
        "members": member_rows[:20],
        "members_qualifying": len(member_rows),
        "stocks": ticker_rows[:20],
        "stocks_qualifying": len(ticker_rows),
        "monthly": monthly_rows,
        "largest_recent": largest_recent,
        "late_filings": late_filings,
        "consensus": consensus,
        "most_active": active,
    }


def main():
    refresh = "--refresh" in sys.argv
    members, sitting_total = load_sitting_trades(refresh)
    analysis = build_analysis(members, sitting_total)

    out_json = os.path.join(HERE, "data", "analysis.json")
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, "w") as f:
        json.dump(analysis, f, indent=1)
    print(f"wrote {out_json}")

    with open(os.path.join(HERE, "template.html")) as f:
        template = f.read()
    html = template.replace(
        "/*__ANALYSIS_JSON__*/null", json.dumps(analysis, separators=(",", ":"))
    )
    if html == template:
        raise SystemExit("template placeholder not found")
    # template.html is a body fragment (claude.ai artifacts supply their own
    # document skeleton); the standalone file needs a doctype or tables render
    # in quirks mode and stop inheriting color.
    with open(os.path.join(HERE, "index.html"), "w") as f:
        f.write('<!doctype html>\n<meta charset="utf-8">\n' + html)
    print(f"wrote index.html ({len(html)//1024} KB)")
    m = analysis["meta"]
    print(
        f"members trading: {m['members_trading']}/{m['sitting_total']}, "
        f"trades: {m['total_trades']}, est volume: ${m['est_volume']:,}, "
        f"data through {m['data_through']}"
    )


if __name__ == "__main__":
    main()
