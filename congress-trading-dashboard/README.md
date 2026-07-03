# Congress Trading Dashboard

A self-contained dashboard of stock trades disclosed under the STOCK Act by
**sitting** U.S. senators and representatives: the highest-performing members,
the highest-performing stocks they buy, and noteworthy trading activity
(largest recent trades, consensus buys, late filings, most active traders).

**Open [`index.html`](index.html)** — it is fully static (inline CSS/JS,
embedded data, no external requests) and renders in light and dark mode.

## Rebuilding

```bash
python3 build.py            # uses cached downloads in .cache/
python3 build.py --refresh  # re-download everything
```

Python 3.8+, stdlib only. The script:

1. Downloads the disclosure dataset from
   [kadoa-org/congress-trading-monitor](https://github.com/kadoa-org/congress-trading-monitor)
   (MIT), which aggregates the House Clerk's Financial Disclosure portal and
   the Senate eFD system and joins each trade to price data (per-trade
   `ret_since` / `excess_since` returns).
2. Filters to sitting members by matching each filer's bioguide ID against
   [unitedstates/congress-legislators](https://github.com/unitedstates/congress-legislators)
   (`legislators-current.json`). Former members and executive-branch (OGE)
   filers are excluded. One photo-less filer record is matched manually
   (Sen. Mike Rounds); the ambiguous single-trade record "A. Mitchell" is
   skipped.
3. Computes the analysis into `data/analysis.json` and injects it into
   `template.html` to produce `index.html`.

## Methodology

- **Member ranking** — excess return vs. the market on disclosed purchases,
  weighted by trade size (range midpoint), for members with ≥ 10
  return-scored buys. Returns run from each purchase date to the latest
  price in the dataset.
- **Stock ranking** — average excess return across sitting-member purchases
  of a ticker; requires ≥ 5 scored buys by ≥ 3 distinct members. Options are
  excluded.
- **Estimated volume** — disclosures give dollar *ranges*; totals use range
  midpoints.

### Caveats

- These are **not true portfolio returns**: members disclose transactions,
  not holdings or weights.
- Trades include those by spouses and dependent children.
- Long-held positions dominate "return since purchase" figures.
- Filings can be amended after publication; ticker/price joins don't cover
  every asset (bonds, private holdings, some funds).
- Research/educational use only — not investment advice.

## Data snapshot

`data/analysis.json` is the committed snapshot the dashboard embeds.
Regenerate with `build.py` to update it.
