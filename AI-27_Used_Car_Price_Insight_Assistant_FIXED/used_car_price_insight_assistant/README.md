# Used Car Price Insight Assistant (AI-27)

## Features
- Upload and preview a used-car CSV with Streamlit.
- Validate required columns.
- Find comparables: same model, within +/-2 years and +/-20,000 km.
- Calculate the median and Fair / High / Low verdict with Pandas.
- Require at least 3 comparables; otherwise show `Not enough data`.
- Generate an explanation, tailored checklist, and exactly 3 negotiation points using Groq.
- Display a comparable-car table and price chart.

## Dataset
`data/used_cars.csv` is a synthetic sample with 180 rows. Replace it with a suitable dataset if required. Required columns:
`car_id, brand, model, year, km_driven, fuel, owners, price_lakhs`

## Run in VS Code
1. Open this folder in VS Code.
2. Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install packages: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and add your Groq API key.
5. Run: `streamlit run app.py`

Never share or commit your `.env` file or API key.

## Streamlit Cloud
Add `GROQ_API_KEY` under the app's Secrets settings. Do not put the key in source code.

## Responsible AI
The output is an estimate, not a valuation. The app does not know the vehicle's actual condition. Use synthetic or public data only; do not upload personal or confidential information.

## Before submission
- Run at least 10 test cases and fill in `test-log.md`.
- Make one prompt change, re-test, and report honestly whether it helped.
- Add the live deployment URL after deploying.
