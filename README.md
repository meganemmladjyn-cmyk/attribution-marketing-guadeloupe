# Multi-Touch Attribution and Budget Optimization

**[Try the budget calculator](https://calculateur-budget-pub.streamlit.app/)**: enter your
spend and sales per channel, get a suggested split. No account, no data stored.
The interface is in French.

![Python](https://img.shields.io/badge/-Python-3776AB?style=flat&logo=Python&logoColor=white)
![Pandas](https://img.shields.io/badge/-Pandas-150458?style=flat&logo=pandas&logoColor=white)
![SciPy](https://img.shields.io/badge/-SciPy-8CAAE6?style=flat&logo=scipy&logoColor=white)
![Power BI](https://img.shields.io/badge/-Power%20BI-F2C811?style=flat&logo=powerbi&logoColor=black)
![Streamlit](https://img.shields.io/badge/-Streamlit-FF4B4B?style=flat&logo=Streamlit&logoColor=white)
![Tests](https://img.shields.io/badge/coverage-97%25-success.svg)
![Licence](https://img.shields.io/badge/licence-MIT-blue.svg)

## Problem

KaribStyle, a fictional e-commerce retailer in the French Caribbean, spreads its
marketing budget across five channels. Its reporting runs on last-click
attribution, the default setting in most analytics tools.

Two questions follow. Does the attribution model change which channels earn
credit? And would reallocating budget on that basis pay off?

## Solution

Four attribution models run on 586,737 ad interactions: first-click, last-click,
linear and time-decay. A SciPy optimizer then searches for the budget split that
maximizes attributed revenue under diminishing returns. A Power BI dashboard
presents both layers.

An online calculator puts the same optimizer in the hands of any advertiser. It
asks for two figures per channel, spend and sales, plus an average basket.

## Try the calculator

**[calculateur-budget-pub.streamlit.app](https://calculateur-budget-pub.streamlit.app/)**

![Budget calculator](visualizations/app_calculator.png)

1. Enter the spend and sales of two to six channels, plus your average basket.
2. Set how far each budget may move, from 10% to 90%.
3. Read the suggested split, in euros and in percent.

Three safeguards keep the answer honest:

- **Stability check.** The optimizer reruns under three saturation assumptions.
  If a channel rises in one and falls in another, the app flags it as uncertain.
- **Limits in plain sight.** Channels stopped by the user's own limit are named.
- **Assumptions on the page.** The limitations are visible without a click.

## Data

- **Source:** [AjNavneet/MultiTouch-Attribution-Marketing-Spend-Optimization](https://github.com/AjNavneet/MultiTouch-Attribution-Marketing-Spend-Optimization), MIT licence
- **Volume:** 586,737 interactions, 240,108 unique users, July 2018
- **Outcome:** 17,639 conversions, 110,231 in attributed value
- **Channels:** Facebook, Paid Search, Online Video, Instagram, Online Display
- **Ad spend:** absent from the file. The 50,000 EUR budget is a simulated
  scenario, labeled as such throughout.

Each cookie forms exactly one journey: no interaction follows a conversion.
4,145 duplicate impressions were kept, since removing them shifts channel credit
by at most 0.12%. The raw file is not versioned; `data/sources.md` documents the
download steps.

## Results

### The model barely moves the ranking

All four models credit 17,639 conversions and 110,231 in value. The channel
ranking never changes.

| Channel | First-click | Last-click | Linear | Time-decay | Spread |
|---|---|---|---|---|---|
| Facebook | 5,177 | 5,301 | 5,219 | 5,249 | 124 |
| Paid Search | 4,757 | 4,547 | 4,681 | 4,617 | 210 |
| Online Video | 3,216 | 3,408 | 3,349 | 3,382 | 192 |
| Instagram | 2,329 | 2,244 | 2,265 | 2,260 | 85 |
| Online Display | 2,160 | 2,139 | 2,124 | 2,130 | 36 |

The widest gap reaches 1.2 points of credit share, on Paid Search. That maps to
roughly 600 EUR on a 50,000 EUR budget.

Two features of the dataset explain this. 42% of converting journeys hold a
single touchpoint, where every model credits the same channel by construction.
And the history spans one month.

Last-click still shows a consistent bias. It underrates journey openers, Paid
Search and Instagram, and overrates the closer, Online Video. With a cutoff at
2.15 ROAS, Online Video passes under last-click and fails under first-click.

### Optimization pays only when costs differ

Two scenarios ran through the optimizer.

| Scenario | ROAS range | Reallocation gain |
|---|---|---|
| Equal cost per impression | 2.19 to 2.23 | 12 EUR (0.01%) |
| Differentiated CPMs | 1.19 to 7.32 | 27,464 EUR (24.9%) |

The first scenario splits the budget by impression volume, which assumes an
identical cost per impression everywhere. ROAS flattens, and nothing is left to
gain. The starting allocation already sits near the optimum of that model.

The second applies plausible but fictional CPMs: 25 EUR for Paid Search down to
4 EUR for Online Display. ROAS then spreads sixfold. The optimizer moves
15,071 EUR of budget, and modeled revenue grows by a quarter.

**The 27,464 EUR figure illustrates a mechanism. It measures nothing.** The
dataset holds no cost per channel. Applying this method would require two
measurements first: real cost per channel, and each channel's response curve.

### The recommendation is bounded, not computed

Under differentiated CPMs, four channels hit the 50% to 200% guardrails.
Widening them to 25% and 400% pushes two channels to -75% and one to +300%. The
bounds, not the saturation curve, set the size of the move. Choosing them is a
business judgment, not a calculation.

A sensitivity run confirms the fragility. The saturation exponent shifts the
recommended move on Paid Search from +3.0% to +25.3%, while the gain stays
negligible in every case.

## Dashboard

Three pages, built in Power BI with a custom colorblind-safe theme shipped as
`visualizations/attribution-marketing-theme.json`.

![Model comparison](visualizations/dashboard_01_model_comparison.png)

![ROAS by channel](visualizations/dashboard_02_roas_by_channel.png)

![Budget allocation](visualizations/dashboard_03_budget_allocation.png)

The full report is exported to `reports/attribution-marketing-dashboard.pdf`.

## Quick Start

```bash
git clone https://github.com/meganemmladjyn-cmyk/attribution-marketing-guadeloupe.git
cd attribution-marketing-guadeloupe
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Run the calculator, which needs no dataset:

```bash
streamlit run app.py
```

To rerun the analysis, download the dataset into `data/raw/`, then open the
notebook:

```bash
marimo edit notebooks/01_exploration.py
```

## Usage

```python
from src.attribution.time_decay import compute_time_decay
from src.optimization.budget_optimizer import optimize_budget

credit = compute_time_decay(interactions, half_life_days=7.0)
allocation = optimize_budget(channels, total_budget=50000.0, alpha=0.8)
```

## Stack

| Layer | Technology |
|---|---|
| Data processing | Python 3.13, pandas |
| Attribution models | Custom modules, `src/attribution/` |
| Budget optimization | SciPy SLSQP, `src/optimization/` |
| Online calculator | Streamlit, `app.py` and `src/calculator/` |
| Notebook | marimo |
| Dashboard | Power BI, DAX |
| Quality | pytest, pytest-cov, ruff |

## Project structure

```
app.py                online budget calculator
src/attribution/      four attribution models
src/calculator/       input validation and stability check
src/optimization/     budget optimizer
notebooks/            marimo exploration notebook
tests/                pytest suite
visualizations/       screenshots, charts and Power BI theme
reports/              exported PDF report and user feedback log
data/sources.md       dataset provenance and licence
```

## Testing

```bash
pytest tests/ --cov=src --cov-report=term-missing
ruff check .
```

23 tests, 97% coverage of `src/`. The suite builds small cases by hand rather than
reading the dataset, so it runs anywhere in a few seconds. One test checks that
the optimizer reaches the true optimum, where one more euro earns the same on
every channel.

## Limitations

- Ad spend, CPMs, the saturation exponent and the reallocation bounds are all
  assumptions, not measurements.
- The dataset covers one month. Longer journeys would widen the gaps between
  models.
- The currency of the conversion value is not documented upstream. Euros are
  assumed throughout.
- The calculator inherits each ad platform's own attribution, usually last-click.
  If two platforms claim the same sale, revenue is overstated.
- The calculator is online, the Power BI dashboard is not. Screenshots and the PDF
  export stand in for it.

## Contact

Built by Mégane Ladjyn, Data Marketing Analyst based in Guadeloupe.

Open to freelance and remote work: [LinkedIn](https://linkedin.com/in/megane-ladjyn)
