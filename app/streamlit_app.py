"""Streamlit front end for the Treatment Effect Estimator Actor on Apify.

Run locally:   streamlit run app/streamlit_app.py
Deploy free:   Streamlit Community Cloud, main file path app/streamlit_app.py

Each visitor uses their own Apify API token. The CSV goes to the visitor's own Apify
account (a key-value store) and the Actor runs there; nothing is stored by this app.
"""

from __future__ import annotations

import io
import os

import altair as alt
import pandas as pd
import streamlit as st
from apify_client import ApifyClient

ACTOR = "kunakai/treatment-effect-estimator"
STORE_URL = "https://apify.com/kunakai/treatment-effect-estimator"
SAMPLE_URL = (
    "https://raw.githubusercontent.com/KunakAI/treatment-effect-estimation-apify-resources/"
    "main/samples/sample_small.csv"
)
METHODS = {
    "t_learner": "T-learner (default)",
    "s_learner": "S-learner (more stable when one group is small)",
    "logistic": "Logistic (0/1 outcomes only, constant effect)",
}

st.set_page_config(page_title="Treatment Effect Estimator", page_icon="📊", layout="wide")


# ---------- helpers ----------


def read_csv_bytes(raw: bytes) -> pd.DataFrame:
    """Read a CSV the way the Actor does: , ; tab | separators, UTF-8 or Latin-1,
    decimal commas when the separator is ';'. Used only to list columns and plot."""
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    first = text.splitlines()[0] if text else ""
    sep = max([",", ";", "\t", "|"], key=first.count)
    return pd.read_csv(io.StringIO(text), sep=sep, decimal="," if sep == ";" else ".")


@st.cache_data(show_spinner=False)
def load_sample() -> bytes:
    import urllib.request

    with urllib.request.urlopen(SAMPLE_URL, timeout=30) as resp:
        return resp.read()


def upload_to_apify(client: ApifyClient, raw: bytes) -> str:
    """Store the CSV in a new unnamed key-value store of the visitor's account and
    return its API URL. The Actor run downloads it with the same account's token."""
    store = client.key_value_stores().get_or_create()
    client.key_value_store(store.id).set_record("input.csv", raw, content_type="text/csv")
    return f"https://api.apify.com/v2/key-value-stores/{store.id}/records/input.csv"


def status_of(run) -> str:
    return str(getattr(run.status, "value", run.status))


def deployment_token() -> str:
    """Optional token set by whoever deploys the app (private deployments only:
    every visitor's runs would be billed to that account)."""
    try:
        return st.secrets.get("APIFY_TOKEN", "")
    except Exception:  # noqa: BLE001 - no secrets file
        return os.environ.get("APIFY_TOKEN", "")


# ---------- sidebar: token ----------

with st.sidebar:
    st.header("Apify account")
    default_token = deployment_token()
    token = st.text_input(
        "Apify API token",
        value="",
        type="password",
        help="Console → Settings → API & Integrations. Runs are billed to this account; "
        "the free Apify plan covers small analyses.",
    )
    token = token or default_token
    st.caption(
        "Your token is only used to call Apify on your behalf and is not stored. "
        "[Get a free Apify account](https://console.apify.com/sign-up)."
    )
    st.divider()
    st.markdown(f"Actor: [{ACTOR}]({STORE_URL})")
    st.caption("Results are statistical estimates, not medical, financial or legal advice.")


# ---------- main ----------

st.title("📊 Treatment Effect Estimator")
st.write(
    "Upload a CSV with one row per unit (patient, customer, user), a 0/1 treatment column "
    "and a numeric outcome. You get the **average treatment effect (ATE)** with a confidence "
    "interval, adjusted for the covariates, and the **individual effect (CATE)** of every row."
)

source = st.radio("Data", ["Sample data (500 synthetic patients)", "Upload a CSV", "CSV URL"], horizontal=True)
raw: bytes | None = None
csv_url: str | None = None

if source.startswith("Sample"):
    raw = load_sample()
    csv_url = SAMPLE_URL
    st.caption(
        "Synthetic data with a known effect of about −2 points. Sicker patients were treated more "
        "often, so the naive comparison points the wrong way."
    )
elif source == "Upload a CSV":
    up = st.file_uploader("CSV file", type=["csv", "txt", "tsv"])
    if up is not None:
        raw = up.getvalue()
    st.caption("Remove names and other direct identifiers before uploading. You are responsible for your data.")
else:
    csv_url = st.text_input("Public URL of a CSV file")
    if csv_url:
        import urllib.request

        try:
            with urllib.request.urlopen(csv_url, timeout=30) as resp:
                raw = resp.read()
        except Exception as e:  # noqa: BLE001 - show any download problem to the user
            st.error(f"Could not download the CSV: {e}")

if raw is None:
    st.stop()

try:
    df = read_csv_bytes(raw)
except Exception as e:  # noqa: BLE001
    st.error(f"Could not read the CSV: {e}")
    st.stop()

with st.expander(f"Preview ({len(df):,} rows, {len(df.columns)} columns)"):
    st.dataframe(df.head(20), width="stretch")

cols = list(df.columns)


def guess(names: list[str]) -> int:
    for i, c in enumerate(cols):
        if c.lower() in names:
            return i
    return 0


c1, c2, c3 = st.columns(3)
treatment = c1.selectbox("Treatment column (1/0 or true/false)", cols, index=guess(["treated", "treatment", "tratado"]))
outcome = c2.selectbox("Outcome column (numeric)", cols, index=guess(["outcome", "converted", "y"]))
id_guess = next((i for i, c in enumerate(cols) if c.lower() in ("patient_id", "user_id", "id")), None)
id_choice = c3.selectbox("ID column (optional)", ["(none)"] + cols, index=0 if id_guess is None else id_guess + 1)
id_column = None if id_choice == "(none)" else id_choice

others = [c for c in cols if c not in (treatment, outcome, id_column)]
covariates = st.multiselect(
    "Covariates (characteristics measured before the treatment)",
    others,
    default=others,
    help="Include everything that influenced both who got treated and the outcome. "
    "Never include variables measured after the treatment.",
)

c4, c5, c6 = st.columns(3)
method = c4.selectbox("Method", list(METHODS), format_func=METHODS.get)
confidence = c5.select_slider("Confidence level", [0.8, 0.9, 0.95, 0.99], value=0.95)
row_level = c6.checkbox("Return per-row effects (CATE)", value=True)

if not st.button("Estimate effect", type="primary", disabled=not token):
    if not token:
        st.info("Enter your Apify API token in the sidebar to run the analysis.")
    st.stop()

client = ApifyClient(token)
with st.status("Running the Actor on Apify…", expanded=False) as status:
    try:
        if csv_url is None:
            status.update(label="Uploading the CSV to your Apify storage…")
            csv_url = upload_to_apify(client, raw)
        run_input = {
            "csvFile": csv_url,
            "treatmentColumn": treatment,
            "outcomeColumn": outcome,
            "covariateColumns": covariates,
            "method": method,
            "confidenceLevel": confidence,
            "returnRowLevel": row_level,
        }
        if id_column:
            run_input["idColumn"] = id_column
        status.update(label="Estimating (usually 10–30 seconds)…")
        run = client.actor(ACTOR).call(run_input=run_input, logger=None)
    except Exception as e:  # noqa: BLE001 - token errors, network, etc.
        status.update(label="Could not run the Actor", state="error")
        st.error(f"Apify error: {e}")
        st.stop()

    if run is None or status_of(run) != "SUCCEEDED":
        status.update(label="The run failed", state="error")
        st.error(getattr(run, "status_message", None) or "The run did not finish.")
        st.stop()
    status.update(label="Done", state="complete")

summary = client.key_value_store(run.default_key_value_store_id).get_record("OUTPUT")["value"]
st.caption(f"[Open this run in Apify Console](https://console.apify.com/view/runs/{run.id})")

# ---------- results: summary ----------

st.header("Average treatment effect")
unit = "probability (percentage points / 100)" if summary["outcome_type"] == "binary" else f"units of `{outcome}`"
tests = summary.get("unadjusted_tests") or {}
if summary["outcome_type"] == "binary":
    sizes = tests.get("sample_sizes", {})
    naive = None
    if "treatment_event_rate" in sizes:
        naive = sizes["treatment_event_rate"] - sizes["control_event_rate"]
else:
    naive = (tests.get("effect_sizes") or {}).get("mean_difference")

m1, m2, m3 = st.columns(3)
m1.metric("Adjusted ATE", f"{summary['ate']:.3f}")
m2.metric(f"{summary['confidence_level']:.0%} confidence interval", f"{summary['ate_ci_lower']:.3f} to {summary['ate_ci_upper']:.3f}")
if naive is not None:
    m3.metric("Naive difference (treated − control)", f"{naive:.3f}")
st.caption(
    f"Effect in {unit}. {summary['n_rows']:,} rows used ({summary['n_treated']:,} treated, "
    f"{summary['n_control']:,} control). Estimator: {summary['ate_estimator'].upper()} with "
    f"{summary['method']}. The naive difference ignores the covariates."
)

if summary["ate_ci_lower"] > 0 or summary["ate_ci_upper"] < 0:
    st.success("The confidence interval does not include 0.")
else:
    st.info("The confidence interval includes 0: the data is compatible with no effect.")
for w in summary.get("warnings") or []:
    st.warning(w)

with st.expander("Full summary (JSON)"):
    st.json(summary)

# ---------- results: individual effects ----------

if not row_level:
    st.stop()

items = client.dataset(run.default_dataset_id).list_items(clean=True).items
effects = pd.DataFrame(items)
if effects.empty:
    st.stop()

st.header("Individual effects (CATE)")
st.caption(
    "Individual effects are noisier than the average and shrink toward 0. Use them to explore "
    "who responds more, not as a verdict for one unit."
)

hist = (
    alt.Chart(effects)
    .mark_bar()
    .encode(alt.X("cate:Q", bin=alt.Bin(maxbins=40), title="CATE"), alt.Y("count()", title="Rows"))
    .properties(height=260)
)
st.altair_chart(hist, width="stretch")

# Join effects with the covariates: by ID column, or by original row position.
# Input columns that share a name with an output field get the suffix "_input".
if id_column:
    merged = effects.merge(df, left_on="unit_id", right_on=id_column, how="left", suffixes=("", "_input"))
else:
    merged = effects.merge(df, left_on="unit_id", right_index=True, how="left", suffixes=("", "_input"))


def merged_name(col: str) -> str:
    return f"{col}_input" if col in effects.columns else col


numeric = [c for c in covariates if pd.api.types.is_numeric_dtype(df[c])]
if numeric:
    x = st.selectbox("Effect by covariate", numeric)
    xm = merged_name(x)
    scatter = (
        alt.Chart(merged)
        .mark_circle(opacity=0.45)
        .encode(
            alt.X(f"{xm}:Q", title=x),
            alt.Y("cate:Q", title="CATE"),
            alt.Color("treated:N", title="Treated"),
        )
        .properties(height=320)
    )
    trend = scatter.transform_loess(xm, "cate").mark_line(color="black")
    st.altair_chart(scatter + trend, width="stretch")

st.download_button(
    "Download individual effects (CSV)",
    effects.to_csv(index=False).encode(),
    file_name="individual_effects.csv",
    mime="text/csv",
)
