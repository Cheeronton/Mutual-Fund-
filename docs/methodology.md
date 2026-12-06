# Methodology

How the overlap numbers are worked out. The code is `api/overlap_api/engine/core.py`;
every rule below has a test in `api/tests/test_engine.py`.

The tool describes portfolios. It does not say whether any overlap is good or bad, and
it does not recommend changes.

## Inputs

- **w(f, s)**: the weight of security *s* in fund *f*, as a percentage of the fund's net
  assets, from the fund's latest monthly portfolio disclosure.
- **V(f)**: the rupees you hold in fund *f*. You enter it as ₹ or as units × latest NAV.
  If any fund has no amount, every fund counts as an equal amount, and the dashboard
  says so.

Each fund uses its own latest published month. Funds publish on different days, so two
funds can have different as-of dates. The dashboard shows each date and flags any
difference.

## Formulas

1. **Pairwise overlap** (the headline number): O(A,B) = Σ min(w(A,s), w(B,s)) over the
   securities both funds hold. Two identical funds score 100%; two funds with nothing in
   common score 0%.
2. **Directional share**: D(A→B) = Σ w(A,s) over the securities both hold, which reads
   as "x% of Fund A is in stocks Fund B also owns". Both directions are shown, because
   they usually differ.
3. **Common holdings**: the count of shared securities, and the Jaccard index
   |A∩B| / |A∪B|, which ignores weights.
4. **Your exposure to each stock**: E(s) = Σ V(f) × w(f,s) / 100, in ₹.
   share(s) = E(s) / total ₹.
5. **Shared-stock exposure**: Σ share(s) over stocks held by two or more of your funds.
6. **Concentration**:
   - top-10 share: the total share of your ten largest positions
   - HHI = Σ share(s)², with shares as fractions
   - effective number of stocks = 1 / HHI. N equal positions give N.

## Worked example

Fund A holds X 8%, Y 6% and Z 5%. Fund B holds X 5%, Y 8% and W 4%. The rest of each
fund is in stocks the other fund doesn't hold.

| | Calculation | Result |
|---|---|---|
| O(A,B) | min(8, 5) + min(6, 8) = 5 + 6 | **11%** |
| D(A→B) | 8 + 6 | **14%** |
| D(B→A) | 5 + 8 | **13%** |
| Common holdings | X, Y | **2** |
| Jaccard | {X, Y} / {X, Y, Z, W} | **0.5** |

With ₹1,00,000 in Fund A and ₹50,000 in Fund B (₹1,50,000 in total):

| Stock | Calculation | E(s) | share(s) |
|---|---|---|---|
| X | 1,00,000 × 8% + 50,000 × 5% | ₹10,500 | 7.00% |
| Y | 1,00,000 × 6% + 50,000 × 8% | ₹10,000 | 6.67% |
| Z | 1,00,000 × 5% | ₹5,000 | 3.33% |
| W | 50,000 × 4% | ₹2,000 | 1.33% |

Shared-stock exposure = 7.00% + 6.67% = **13.67%**, because only X and Y are held by
both funds.

The tests also cover:
- identical funds (100%)
- disjoint funds (0%)
- a single fund (no pairs)
- weights that don't add up to 100
- duplicate ISIN rows

## What is matched

- Securities are matched by ISIN. Duplicate rows for one ISIN, such as two lots of the
  same share, are added together.
- **Kept apart, never matched:** cash, TREPS, net current assets and derivatives. They
  appear as separate rows under "Not matched across funds".
- **Rows with no ISIN** stay in the fund but can only match themselves.
- **Weights as disclosed:** they are used exactly as published. If a fund's rows add up
  to more than 3 points away from 100%, the dashboard shows a note; nothing is
  rescaled silently.
- **Arbitrage funds:** these hold matched stock and futures positions, so the dashboard
  notes that their stock weights overstate market exposure.

## Options

- **Total portfolio or equity only.** Equity only keeps equity rows (domestic, foreign,
  ADR/GDR and preference shares) and rescales each fund's equity weights to add up to
  100%.
- **Match by security or by company.**
  - Company matching groups different securities of one company, such as fully and
    partly paid shares.
  - An Indian ISIN reads: `IN` + issuer type (1 character) + issuer code (4) + security
    type (2) + serial number (2) + check digit. NSDL allots ISINs in India, and the
    secondary sources checked for M2 agree on this layout.
  - Securities are grouped when they share the first 7 characters of an `INE` (company)
    ISIN. Other ISINs are not grouped.
  - Still to do: confirm the layout against NSDL's own published description when real
    holdings arrive (M3).
- **Look-through.**
  - Units of mutual funds and ETFs (ISINs starting `INF`) are replaced by that fund's own
    latest holdings, scaled by the units' weight. This goes at most two levels deep.
  - Units whose portfolio isn't available stay as units, and the dashboard names them.

## Interpretation bands

The colours and labels are a rule of thumb, not advice:
- below 20%: low
- 20–40%: moderate
- above 40%: high

The cut-offs are set in one place (`Bands` in the engine).

## Data

- Holdings come from each AMC's monthly portfolio disclosure (from M3). Until then the
  dashboard runs on invented SAMPLE portfolios, labelled SAMPLE everywhere.
- NAVs come from mfapi.in (see `docs/decisions/0002-m1-fund-data-source.md`).
