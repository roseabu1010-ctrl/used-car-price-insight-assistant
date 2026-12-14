import os
import json
import streamlit as st
import pandas as pd
import altair as alt
from dotenv import load_dotenv
from groq import Groq

st.set_page_config(page_title="Used Car Price Insight Assistant", page_icon="🚗", layout="wide")
st.title("🚗 Used Car Price Insight Assistant")
st.caption("Compare a used car with similar listings and understand its asking price.")

st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        border: 1px solid rgba(49, 51, 63, 0.12);
        border-radius: 12px;
        padding: 14px;
        background: rgba(255, 255, 255, 0.6);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

REQUIRED_COLUMNS = [
    "car_id", "brand", "model", "year", "km_driven",
    "fuel", "owners", "price_lakhs"
]

def get_api_key():
    # Streamlit Community Cloud: use st.secrets.
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        if key:
            return key
    except Exception:
        pass

    # Local VS Code: use .env.
    load_dotenv()
    return os.getenv("GROQ_API_KEY", "")

def validate_data(df):
    if df.empty:
        return False, "The uploaded CSV is empty."
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return False, "Missing required columns: " + ", ".join(missing)

    df = df.copy()
    numeric_cols = ["year", "km_driven", "owners", "price_lakhs"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[numeric_cols].isna().any().any():
        return False, "Some numeric columns contain blank or invalid values."
    if (df["price_lakhs"] <= 0).any():
        return False, "All price_lakhs values must be greater than zero."
    if (df["km_driven"] < 0).any():
        return False, "km_driven cannot be negative."
    if df["car_id"].duplicated().any():
        return False, "car_id values must be unique."
    return True, ""

def get_comparables(df, selected):
    # Same model, within +/- 2 manufacturing years and +/- 20,000 km.
    candidates = df[
        (df["model"].astype(str).str.lower() == str(selected["model"]).lower()) &
        ((df["year"] - selected["year"]).abs() <= 2) &
        ((df["km_driven"] - selected["km_driven"]).abs() <= 20000) &
        (df["car_id"].astype(str) != str(selected["car_id"]))
    ].copy()
    return candidates

def calculate_verdict(price, median_price, comparable_count):
    if comparable_count < 3:
        return "Not enough data"
    lower = median_price * 0.90
    upper = median_price * 1.10
    if price < lower:
        return "Low"
    if price > upper:
        return "High"
    return "Fair"

def ask_groq(selected, comparables, verdict, median_price):
    api_key = get_api_key()
    if not api_key:
        return None, "Groq API key not found. Add GROQ_API_KEY to your .env file."

    # Send only the fields needed by the prompt, never the complete CSV.
    selected_info = {
        "brand": str(selected["brand"]),
        "model": str(selected["model"]),
        "year": int(selected["year"]),
        "km_driven": int(selected["km_driven"]),
        "fuel": str(selected["fuel"]),
        "owners": int(selected["owners"]),
        "asking_price_lakhs": float(selected["price_lakhs"])
    }
    comparable_info = comparables[
        ["year", "km_driven", "fuel", "owners", "price_lakhs"]
    ].head(10).to_dict(orient="records")

    prompt_data = {
        "selected_car": selected_info,
        "comparable_cars": comparable_info,
        "pandas_verdict": verdict,
        "comparable_median_lakhs": round(float(median_price), 2) if pd.notna(median_price) else None
    }

    prompt = f"""
You are a careful used-car shopping assistant.
Use only the supplied data. Do not change or recalculate the verdict.
The verdict was calculated by a Pandas rule and must be repeated exactly.
Do not claim to know the vehicle's mechanical or physical condition.
If the verdict is 'Not enough data', clearly say that there is insufficient
comparison data and do not call the price fair, high, or low.

Return these sections:
1. Price explanation (2-3 sentences)
2. Pre-purchase checklist tailored to fuel type and vehicle age
3. Exactly 3 practical negotiation points based on the supplied data

Treat the price as an estimate, not a professional valuation.
Data:
{json.dumps(prompt_data, ensure_ascii=False)}
"""

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You explain used-car price comparisons responsibly."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=900
        )
        return response.choices[0].message.content, None
    except Exception as exc:
        return None, f"Groq API error: {exc}"

uploaded_file = st.file_uploader("Upload used_cars.csv", type=["csv"])

if uploaded_file is None:
    st.info("Upload a CSV file to begin. You can also use the sample file in the data folder.")
    sample_path = os.path.join("data", "used_cars.csv")
    if os.path.exists(sample_path) and st.button("Load sample dataset"):
        st.session_state["car_df"] = pd.read_csv(sample_path)
        st.rerun()
else:
    try:
        st.session_state["car_df"] = pd.read_csv(uploaded_file)
    except Exception as exc:
        st.error(f"Could not read this CSV file: {exc}")

if "car_df" in st.session_state:
    df = st.session_state["car_df"].copy()
    valid, message = validate_data(df)

    if not valid:
        st.error(message)
    else:
        for col in ["year", "km_driven", "owners", "price_lakhs"]:
            df[col] = pd.to_numeric(df[col])
        df["car_id"] = df["car_id"].astype(str)
        st.success(f"Dataset loaded successfully: {len(df)} rows.")
        st.subheader("Dataset preview")
        st.dataframe(df.head(20), use_container_width=True)

        if len(df) < 150:
            st.warning("Assignment requirement: dataset should contain at least 150 rows.")

        st.subheader("Choose a car")
        finder_col1, finder_col2 = st.columns(2)
        brand_options = ["All brands"] + sorted(df["brand"].astype(str).unique().tolist())
        selected_brand = finder_col1.selectbox("Filter by brand", brand_options)

        filtered_cars = df if selected_brand == "All brands" else df[df["brand"].astype(str) == selected_brand]
        model_options = ["All models"] + sorted(filtered_cars["model"].astype(str).unique().tolist())
        selected_model = finder_col2.selectbox("Filter by model", model_options)

        if selected_model != "All models":
            filtered_cars = filtered_cars[filtered_cars["model"].astype(str) == selected_model]

        car_options = filtered_cars["car_id"].tolist()
        if not car_options:
            st.info("No cars match these filters.")
            st.stop()
        chosen_id = st.selectbox("Select car ID", car_options)
        selected = df.loc[df["car_id"] == chosen_id].iloc[0]
        comparables = get_comparables(df, selected)
        comparable_count = len(comparables)
        median_price = comparables["price_lakhs"].median() if comparable_count else float("nan")
        verdict = calculate_verdict(float(selected["price_lakhs"]), median_price, comparable_count)

        c1, c2, c3 = st.columns(3)
        c1.metric("Asking price", f"₹{selected['price_lakhs']:.2f} lakh")
        c2.metric("Comparable cars", comparable_count)
        c3.metric("Comparable median", f"₹{median_price:.2f} lakh" if comparable_count else "N/A")

        st.subheader("Price verdict")
        if verdict == "Fair":
            st.success("FAIR — within 10% of the comparable median.")
        elif verdict == "High":
            st.warning("HIGH — more than 10% above the comparable median.")
        elif verdict == "Low":
            st.info("LOW — more than 10% below the comparable median.")
        else:
            st.error("NOT ENOUGH DATA — at least 3 comparable cars are required.")

        st.caption("This is an estimate based on the uploaded dataset, not a professional valuation.")

        comparison_tab, market_tab = st.tabs(["Comparable analysis", "Market overview"])

        with comparison_tab:
            st.subheader("Comparable cars")
            if comparable_count:
                comparison_table = comparables[
                    ["car_id", "brand", "model", "year", "km_driven", "fuel", "owners", "price_lakhs"]
                ].copy()
                comparison_table["Difference from median (₹ lakh)"] = (
                    comparison_table["price_lakhs"] - median_price
                ).round(2)
                st.dataframe(comparison_table, use_container_width=True)

                chart_df = comparables[["car_id", "price_lakhs"]].copy()
                chart_df["Type"] = "Comparable"
                selected_point = pd.DataFrame({
                    "car_id": [str(selected["car_id"])],
                    "price_lakhs": [float(selected["price_lakhs"])],
                    "Type": ["Selected car"]
                })
                chart_df = pd.concat([chart_df, selected_point], ignore_index=True)

                bars = alt.Chart(chart_df).mark_bar().encode(
                    x=alt.X("car_id:N", title="Car ID", sort=None),
                    y=alt.Y("price_lakhs:Q", title="Price (₹ lakhs)"),
                    color=alt.Color(
                        "Type:N",
                        scale=alt.Scale(
                            domain=["Comparable", "Selected car"],
                            range=["#94a3b8", "#2563eb"],
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("car_id:N", title="Car"),
                        alt.Tooltip("price_lakhs:Q", title="Price (₹ lakh)", format=".2f"),
                        alt.Tooltip("Type:N"),
                    ],
                )
                median_rule = alt.Chart(
                    pd.DataFrame({"median": [median_price]})
                ).mark_rule(
                    color="#dc2626",
                    strokeDash=[5, 5],
                ).encode(y="median:Q")
                median_text = alt.Chart(
                    pd.DataFrame({"median": [median_price], "label": [f"Median ₹{median_price:.2f} lakh"]})
                ).mark_text(
                    align="left",
                    dx=6,
                    dy=-8,
                    color="#dc2626",
                ).encode(
                    x=alt.value(10),
                    y="median:Q",
                    text="label:N",
                )
                st.altair_chart(
                    (bars + median_rule + median_text).properties(
                        height=320,
                        title="Comparable prices with median benchmark",
                    ),
                    use_container_width=True,
                )
            else:
                st.info("No comparable cars found for this selection.")

        with market_tab:
            st.subheader("Dataset-wide trends")
            market_col1, market_col2 = st.columns(2)

            price_histogram = alt.Chart(df).mark_bar(
                opacity=0.85,
                cornerRadiusTopLeft=3,
                cornerRadiusTopRight=3,
            ).encode(
                x=alt.X("price_lakhs:Q", bin=alt.Bin(maxbins=20), title="Price (₹ lakhs)"),
                y=alt.Y("count()", title="Number of listings"),
                tooltip=[alt.Tooltip("count()", title="Listings")],
            ).properties(height=300, title="Price distribution")
            market_col1.altair_chart(price_histogram, use_container_width=True)

            brand_summary = (
                df.groupby("brand", as_index=False)
                .agg(
                    AveragePrice=("price_lakhs", "mean"),
                    Listings=("car_id", "count"),
                )
                .sort_values("AveragePrice", ascending=False)
            )
            brand_chart = alt.Chart(brand_summary).mark_bar(
                cornerRadiusTopLeft=4,
                cornerRadiusTopRight=4,
            ).encode(
                x=alt.X("AveragePrice:Q", title="Average price (₹ lakhs)"),
                y=alt.Y("brand:N", sort="-x", title="Brand"),
                color=alt.Color("Listings:Q", scale=alt.Scale(scheme="blues")),
                tooltip=[
                    alt.Tooltip("brand:N"),
                    alt.Tooltip("AveragePrice:Q", format=".2f", title="Average (₹ lakh)"),
                    alt.Tooltip("Listings:Q", title="Listings"),
                ],
            ).properties(height=300, title="Average price by brand")
            market_col2.altair_chart(brand_chart, use_container_width=True)

            scatter_chart = alt.Chart(df).mark_circle(size=45, opacity=0.55).encode(
                x=alt.X("km_driven:Q", title="Kilometres driven"),
                y=alt.Y("price_lakhs:Q", title="Price (₹ lakhs)"),
                color=alt.Color("fuel:N", title="Fuel"),
                tooltip=[
                    alt.Tooltip("car_id:N", title="Car"),
                    alt.Tooltip("brand:N"),
                    alt.Tooltip("model:N"),
                    alt.Tooltip("year:O"),
                    alt.Tooltip("km_driven:Q", title="KM"),
                    alt.Tooltip("price_lakhs:Q", title="Price (₹ lakh)", format=".2f"),
                ],
            ).properties(height=330, title="Price versus kilometres driven")

            selected_marker = alt.Chart(
                pd.DataFrame({
                    "km_driven": [float(selected["km_driven"])],
                    "price_lakhs": [float(selected["price_lakhs"])],
                    "car_id": [str(selected["car_id"])],
                })
            ).mark_point(
                size=180,
                shape="diamond",
                filled=True,
                color="#dc2626",
            ).encode(
                x="km_driven:Q",
                y="price_lakhs:Q",
                tooltip=["car_id:N", "km_driven:Q", "price_lakhs:Q"],
            )
            st.altair_chart(scatter_chart + selected_marker, use_container_width=True)

        st.subheader("AI insights")
        if st.button("Generate AI explanation, checklist and negotiation points"):
            with st.spinner("Generating insights with Groq..."):
                ai_text, error = ask_groq(selected, comparables, verdict, median_price)
            if error:
                st.error(error)
            elif ai_text:
                st.markdown(ai_text)
