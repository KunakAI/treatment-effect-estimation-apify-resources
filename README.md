# Treatment Effect Estimator: examples and sample data

Examples for the [**Treatment Effect Estimator**](https://apify.com/kunakai/treatment-effect-estimator)
Actor on Apify Store. It answers *how much did a treatment change an outcome?* from a CSV:

- the **[average treatment effect (ATE)](#glossary)** with a [confidence interval](#glossary), adjusted for
  differences between treated and control units (doubly robust [AIPW](#glossary) estimator with
  cross-fitting), and
- the **[individual effect (CATE)](#glossary)** of every row, to see who benefits more.

It works for [A/B tests and randomized trials](#glossary), and for [observational studies](#glossary) when
the data includes the variables that drove who got treated. Typical uses are [uplift modeling](#glossary)
and health outcomes research. New to these terms? See
[What is a treatment effect, and why estimate it?](#what-is-a-treatment-effect-and-why-estimate-it) and the
[Glossary](#glossary).

This repo holds the sample data and ready-to-run examples. It is not the Actor's source code.

| | What | Run it |
|---|---|---|
| 📓 | [`notebooks/quickstart.ipynb`](notebooks/quickstart.ipynb): call the Actor from Python, compare the naive and adjusted effect, plot individual effects, analyze your own CSV | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/KunakAI/treatment-effect-estimation-apify-resources/blob/main/notebooks/quickstart.ipynb) |
| 🤖 | [`agent/langchain_agent.py`](agent/langchain_agent.py): a LangChain agent with Claude that uses the Actor through the Apify MCP server | `python agent/langchain_agent.py` |
| 🖥️ | [`app/streamlit_app.py`](app/streamlit_app.py): a point-and-click web app | [Open the app](https://treatment-effect-estimation-apify-resources-kunak-tech.streamlit.app/) or `streamlit run app/streamlit_app.py` |
| 📄 | [`samples/sample_small.csv`](samples/sample_small.csv): 500 synthetic patients with a known effect | Prefill of the Actor |

Everything uses your own [Apify account](https://console.apify.com/sign-up) and
[API token](#get-your-apify-api-token). Runs are billed to that account; the free plan's monthly
credit covers small analyses.

### Get your Apify API token

A new Apify account has no API token, so create one before your first run:

1. [Sign up](https://console.apify.com/sign-up) for a free Apify account, or sign in.
2. In Apify Console, go to [**Settings → API & Integrations**](https://console.apify.com/settings/integrations).
3. In **Personal API tokens**, select **Create a new token**.
4. Give it a name that says where you will use it (for example, `treatment-effect-notebook`) and
   choose an expiration. The default is 90 days; after that, the token stops working and you
   create a new one.
5. Select **Create**, then copy the token. **Apify shows it only once**: store it in a password
   manager. If you lose it, rotate the token or create a new one.

Then pass it to the resource you use:

| Resource | Where the token goes |
|---|---|
| Notebook | In Colab, a secret named `APIFY_TOKEN` (key icon in the left panel). Elsewhere, the `APIFY_TOKEN` environment variable, or paste it when asked |
| LangChain agent | The `APIFY_TOKEN` environment variable |
| MCP clients | The `Authorization: Bearer <APIFY_TOKEN>` header |
| Streamlit app | The **Apify API token** field in the sidebar |

Treat the token like a password. It can run Actors and read the data in your account, and runs made
with it are billed to you. Don't paste it into code you share or commit it to a repository. If it
leaks, rotate it on the same Console page. To limit what a token can do, see
[API tokens with limited permissions](https://docs.apify.com/account/api-tokens/limited-permissions).
More details: [API tokens](https://docs.apify.com/account/api-tokens) in the Apify docs.

## What is a treatment effect, and why estimate it?

A **treatment** is anything you do to some units and not to others: a drug, a discount email, a new
checkout flow, a training program for store staff. Its **effect** on one unit is the difference between the
outcome the unit had and the outcome it would have had otherwise. You never see both for the same unit: a patient either took the drug or did not, and the outcome of the path not taken is unobservable. This is the [**fundamental problem of causal inference**](https://en.wikipedia.org/wiki/Rubin_causal_model#The_fundamental_problem_of_causal_inference) ([Holland, 1986](https://www.jstor.org/stable/2289064)), and it is why effects have to be estimated from groups of units, comparing treated units with similar untreated ones (the [potential outcomes](https://en.wikipedia.org/wiki/Rubin_causal_model) framework).

The **average treatment effect (ATE)** is the average of those individual effects: the mean outcome if
everyone were treated minus the mean outcome if no one were. It answers the question behind most decisions:

- **Marketing:** did the campaign raise conversions, and by how much? An ATE of +2 percentage points on a
  list of 100,000 customers means about 2,000 extra conversions, which you can weigh against the campaign's
  cost.
- **Health:** did patients in a care program have fewer readmissions than they would have had without it?
- **Product:** did the new onboarding raise revenue per user, or is the A/B test difference just noise?
- **Operations and policy:** did stores whose staff got training sell more, given that the stores chosen for
  training were larger to begin with?

The ATE comes with a **confidence interval**: a range of plausible values for the effect, calculated so that 95% of intervals built this way contain the true effect. If the whole range is above 0, or the whole range is below 0, the treatment most likely had an effect in that direction. If the range includes 0, the data cannot tell the effect apart from no effect at all.

**Why not just compare the two group averages?** Because the groups often differed before the treatment. If
older patients are more likely to get a treatment and also more likely to have worse outcomes, the treated
group looks worse even when the treatment helps. This is **[confounding](https://en.wikipedia.org/wiki/Confounding)**.
In the [sample data](#sample-data), the naive comparison says the treatment raises the symptom score by 2.14
points (harmful), and the adjusted ATE says it lowers it by 2.60 (helpful). The Actor adjusts for the
covariates you choose. In a randomized A/B test there is no confounding by design, and adjusting for
covariates usually makes the estimate more precise.

The **conditional average treatment effect (CATE)** is the expected effect for units with given
characteristics, such as patients aged 70 with a high baseline score. The Actor estimates it for every row, so
you can see who benefits more, who benefits less and who may be harmed. In marketing this is **uplift
modeling**: target the customers whose behavior the campaign changes, not those who would buy anyway.

**Two frameworks.** Causal inference has two main languages. The [potential outcomes framework](https://en.wikipedia.org/wiki/Rubin_causal_model) (Neyman and Rubin) defines an effect as the difference between the outcomes a unit would have with and without the treatment. [Structural causal models](https://en.wikipedia.org/wiki/Causal_model) (Pearl) describe how variables cause each other with a [causal graph](https://en.wikipedia.org/wiki/Causal_graph), and use it to work out which variables must be adjusted for. This Actor works in the potential outcomes framework: it estimates the ATE and CATE assuming that the covariates you give it account for confounding. The two frameworks are compatible. If you draw a causal graph of your problem, the [backdoor criterion](https://en.wikipedia.org/wiki/Causal_model#Backdoor_adjustment) tells you which covariates to pass to the Actor, and tools such as [DAGitty](https://www.dagitty.net/) find them for you. For an overview of both, see [Pearl (2009)](https://projecteuclid.org/journals/statistics-surveys/volume-3/issue-none/Causal-inference-in-statistics-An-overview/10.1214/09-SS057.full).

## Use it from an AI agent (MCP)

Ask an AI agent whether a program or a campaign worked, and it will write its own analysis on the spot.
It may compare the treated group with the untreated one and call the difference the effect, or it may
notice that the groups differ and adjust for it. Either way the analysis is improvised: it can be right
or wrong, it can change from one run to the next, it rarely comes with a measure of uncertainty, and
nobody reviews it. With this Actor as a tool, the agent hands the estimate to a fixed, documented method
(doubly robust AIPW with cross-fitting) and gets back the same result for the same data, with a
confidence interval and warnings, that it can report as is.

The Actor is a tool on Apify's hosted [MCP](#glossary) server. Any MCP client (Claude, Cursor, VS Code, your own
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

**Try it online:** [treatment-effect-estimation-apify-resources-kunak-tech.streamlit.app](https://treatment-effect-estimation-apify-resources-kunak-tech.streamlit.app/).
Enter your [Apify API token](#get-your-apify-api-token) in the sidebar; runs are billed to your account.
If the app has been idle, it shows a button to wake it up, which takes a few seconds.

Or run it locally:

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Pick the sample data, upload a CSV or paste a URL, choose the columns and click **Estimate effect**.
The app shows the adjusted ATE next to the naive difference, the warnings, a histogram of individual
effects and how the effect changes with each numeric covariate, and lets you download the effects.

Uploaded CSVs are stored in a new key-value store in **your** Apify account (it expires with your plan's
data retention), and the Actor runs there. The app does not keep your data or your token.

**Deploy your own copy for free** on [Streamlit Community Cloud](https://streamlit.io/cloud): sign in with GitHub,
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

## FAQ

### My data already has the outcome. Why does the Actor need to train models?

Because the outcome is not the effect. The effect for one unit is its outcome **with** the treatment minus
its outcome **without** it, and each row shows only one of the two: a treated patient's outcome without
treatment, or an untreated patient's outcome with it, is never observed (the
[fundamental problem of causal inference](#what-is-a-treatment-effect-and-why-estimate-it)). No row
contains its effect, so the effect has to be estimated.

The models predict the missing outcome of each row from similar units in the other group. A plain
difference between the averages of the two groups only works when the groups are comparable, as in a
randomized A/B test. In the [sample data](#sample-data) it says the treatment raises symptoms by 2.14
points, because sicker patients were treated more often; adjusted for age, sex and baseline symptoms, the
estimate is a reduction of 2.60 points. The effect built into that synthetic data (about 2 points) is
known only because the data was generated; with real data, it is not in any column.

What the Actor adds: an effect adjusted for the differences between the groups, a confidence interval,
the individual effect (CATE) of every row to see who benefits more, and warnings when groups are small or
barely comparable. In a large randomized A/B test the plain difference already estimates the average
effect well, and the Actor adds mainly the interval, some precision from the covariates and the individual
effects. It makes the biggest difference with observational data, where someone chose who got the
treatment.

### Can it predict the outcome or the effect for new rows without an outcome?

No. Each run estimates effects for the rows of the CSV it receives, and those rows need both the
treatment and the outcome: rows with a missing outcome are dropped. The models are trained for that run
and not kept.

## Glossary

| Term | Meaning |
|---|---|
| **Treatment / control** | The treated units got the intervention (drug, campaign, feature); the control units did not. In the CSV, 1 = treated and 0 = control. |
| **Outcome** | What you measure after the treatment: a symptom score, a purchase, revenue, a readmission. |
| **Covariates** | Characteristics measured *before* the treatment, such as age, sex or a baseline value. The Actor uses them to compare like with like. |
| **[ATE](https://en.wikipedia.org/wiki/Average_treatment_effect)** (average treatment effect) | Mean outcome if every unit were treated minus mean outcome if none were. |
| **[CATE](https://en.wikipedia.org/wiki/Average_treatment_effect#Heterogenous_treatment_effects)** (conditional average treatment effect) | The average effect for units with given covariate values. The Actor reports it per row as the individual effect. |
| **[Confidence interval](https://en.wikipedia.org/wiki/Confidence_interval)** | Range of effects compatible with the data at the chosen confidence level (95% by default). |
| **[Confounding](https://en.wikipedia.org/wiki/Confounding)** | A factor that affects both who gets treated and the outcome, which biases a naive comparison. |
| **[Randomized trial](https://en.wikipedia.org/wiki/Randomized_controlled_trial) / [A/B test](https://en.wikipedia.org/wiki/A/B_testing)** | A study where chance decides who is treated, so there is no confounding by design. |
| **[Observational study](https://en.wikipedia.org/wiki/Observational_study)** | Data where treatment was not assigned by chance, such as medical records or past campaigns. |
| **[Propensity score](https://en.wikipedia.org/wiki/Propensity_score_matching)** | The probability that a unit is treated, given its covariates. |
| **[AIPW](https://en.wikipedia.org/wiki/Inverse_probability_weighting#Augmented_inverse_probability_weighted_estimator_%28AIPWE%29)** (augmented inverse probability weighting) | A *doubly robust* estimator of the ATE that combines an outcome model with the propensity score. |
| **[Cross-fitting](https://arxiv.org/abs/1608.00060)** | Each row is predicted by models trained on the other rows, which avoids overfitting bias. |
| **[T-learner and S-learner](https://arxiv.org/abs/1706.03461)** | Ways to estimate the CATE with machine learning: two outcome models, one per group (T), or a single model with the treatment as a feature (S). |
| **[Uplift modeling](https://en.wikipedia.org/wiki/Uplift_modelling)** | Using the CATE to target the units whose outcome the treatment changes the most. |
| **[MCP](https://modelcontextprotocol.io)** (Model Context Protocol) | An open standard that lets AI agents discover and call external tools, such as this Actor. |

For a free, in-depth introduction, see [*Causal Inference: What If*](https://miguelhernan.org/whatifbook) by
Hernán and Robins.

## License

Code: [MIT](LICENSE). Sample data: CC0 1.0 (public domain).
