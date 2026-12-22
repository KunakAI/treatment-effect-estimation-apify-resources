# Treatment Effect Estimator: examples and sample data

Examples for the [**Treatment Effect Estimator**](https://apify.com/kunakai/treatment-effect-estimator)
Actor on Apify Store. It answers *how much did a treatment change an outcome?* from a CSV:

- the **average treatment effect (ATE)** with a confidence interval, adjusted for differences between
  treated and control units (doubly robust AIPW estimator with cross-fitting), and
- the **individual effect (CATE)** of every row, to see who benefits more.

It works for A/B tests and randomized trials, and for observational studies when the data includes the
variables that drove who got treated. Typical uses are uplift modeling and health outcomes research.

This repo holds the sample data and ready-to-run examples. It is not the Actor's source code.

| | What | Run it |
|---|---|---|
| 📓 | [`notebooks/quickstart.ipynb`](notebooks/quickstart.ipynb): call the Actor from Python, compare the naive and adjusted effect, plot individual effects, analyze your own CSV | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/KunakAI/treatment-effect-estimation-apify-resources/blob/main/notebooks/quickstart.ipynb) |
| 🤖 | [`agent/langchain_agent.py`](agent/langchain_agent.py): a LangChain agent with Claude that uses the Actor through the Apify MCP server | `python agent/langchain_agent.py` |
| 🖥️ | [`app/streamlit_app.py`](app/streamlit_app.py): a point-and-click web app | `streamlit run app/streamlit_app.py` |
| 📄 | [`samples/sample_small.csv`](samples/sample_small.csv): 500 synthetic patients with a known effect | Prefill of the Actor |

Everything uses your own [Apify account](https://console.apify.com/sign-up) and API token
(Console → Settings → API & Integrations). Runs are billed to that account; the free plan's monthly
credit covers small analyses.

## Use it from an AI agent (MCP)

The Actor is a tool on Apify's hosted MCP server. Any MCP client (Claude, Cursor, VS Code, your own
agent) can run it and read the results:

```json
{
  "mcpServers": {
    "treatment-effect": {
      "url": "https://mcp.apify.com?tools=kunakai/treatment-effect-estimator",
      "headers": { "Authorization": "Bearer <APIFY_TOKEN>" }
    }
  }
}
```

`tools=` loads only this Actor. Apify adds the tools to read a run's results: `get-key-value-store-record`
for the summary (record `OUTPUT`) and `get-dataset-items` for the individual effects. Clients that
support OAuth can drop the header and sign in to Apify instead. See
[Apify MCP](https://docs.apify.com/platform/integrations/mcp).

### LangChain agent

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r agent/requirements.txt
export APIFY_TOKEN=...          # Apify
export ANTHROPIC_API_KEY=...    # https://console.anthropic.com
python agent/langchain_agent.py                       # asks about the sample data
python agent/langchain_agent.py "Did variant B raise conversions? Data: https://example.com/ab_test.csv"
python agent/langchain_agent.py --list-tools          # only lists the MCP tools, no Claude call
```

The agent connects to the MCP server with
[`langchain-mcp-adapters`](https://github.com/langchain-ai/langchain-mcp-adapters), gets the tools above
and lets Claude choose the treatment, outcome and covariate columns, run the Actor, read the summary and
explain it, including the warnings. When a column name is wrong, the run fails with a message that lists
the available columns, so the agent can fix the input and retry. Each question costs one or a few Actor
runs plus the Claude API tokens.

## Streamlit app

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Pick the sample data, upload a CSV or paste a URL, choose the columns and click **Estimate effect**.
The app shows the adjusted ATE next to the naive difference, the warnings, a histogram of individual
effects and how the effect changes with each numeric covariate, and lets you download the effects.

Uploaded CSVs are stored in a new key-value store in **your** Apify account (it expires with your plan's
data retention), and the Actor runs there. The app does not keep your data or your token.

**Deploy it for free** on [Streamlit Community Cloud](https://streamlit.io/cloud): sign in with GitHub,
**Create app** → this repo, branch `main`, main file `app/streamlit_app.py`. Visitors enter their own
Apify token. Do not set an `APIFY_TOKEN` secret on a public deployment: every visitor's runs would be
billed to that account. Hugging Face Spaces (Streamlit SDK) is another free option.

## Sample data

`samples/sample_small.csv`: 500 fully synthetic patients (no real people), the Actor's default input.

| Column | Description |
|---|---|
| `patient_id` | Unit identifier |
| `age` | Age in years (25–79) |
| `sex` | `F` or `M` |
| `baseline_score` | Symptom score before treatment (higher = worse) |
| `treated` | 1 = treated, 0 = control |
| `outcome` | Symptom score after treatment (higher = worse) |

The data has a known effect: the treatment lowers the score by about 2 points (sample average −1.97),
more in older patients. Older patients and patients with a worse baseline are more likely to be treated,
so the naive treated-minus-control difference is **+2.14** and wrongly suggests the treatment is harmful.
The Actor's adjusted ATE is **−2.60 (95% CI −3.64 to −1.56)**.

| Actor input | Value |
|---|---|
| CSV file | `https://raw.githubusercontent.com/KunakAI/treatment-effect-estimation-apify-resources/main/samples/sample_small.csv` |
| Treatment column | `treated` |
| Outcome column | `outcome` |
| Covariate columns | `age`, `sex`, `baseline_score` |
| ID column | `patient_id` |

## Assumptions and data

With observational data, the estimate is causal only if every factor that affected both treatment and
outcome is among the covariates, every kind of unit could have been either treated or not, and one unit's
treatment does not change another's outcome. In a randomized A/B test the first two hold by design.

Remove names and other direct identifiers before uploading data; you are responsible for having a legal
basis to process it. Results are statistical estimates, not medical, financial or legal advice.

## License

Code: [MIT](LICENSE). Sample data: CC0 1.0 (public domain).
