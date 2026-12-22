"""LangChain agent that estimates treatment effects through the Apify MCP server.

The agent gets the Treatment Effect Estimator Actor as a tool from Apify's hosted MCP
server (https://mcp.apify.com), plus Apify's tools to read the run's results. Claude
decides the input (treatment, outcome and covariate columns), runs the Actor, reads the
summary and explains it.

    pip install -r agent/requirements.txt
    export APIFY_TOKEN=...          # Apify Console → Settings → API & Integrations
    export ANTHROPIC_API_KEY=...    # https://console.anthropic.com
    python agent/langchain_agent.py                     # question about the sample data
    python agent/langchain_agent.py "Your question, including a public CSV URL"
    python agent/langchain_agent.py --list-tools        # only list the MCP tools (no Claude call)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient

# `tools=` limits the server to this Actor; Apify adds the tools to read run results.
MCP_URL = "https://mcp.apify.com?tools=kunakai/treatment-effect-estimator"
MODEL = "claude-opus-5-5"

SAMPLE_QUESTION = (
    "I ran an observational study. The data is at "
    "https://raw.githubusercontent.com/KunakAI/treatment-effect-estimation-apify-resources/main/samples/sample_small.csv "
    "with one row per patient: patient_id, age, sex, baseline_score (symptoms before treatment), "
    "treated (1/0) and outcome (symptoms after treatment, lower is better). "
    "Did the treatment reduce symptoms? Does the effect depend on age?"
)

SYSTEM_PROMPT = """You are a careful data analyst who answers causal questions with the \
Treatment Effect Estimator tool.

How to use the tool:
- The CSV needs one row per unit, a 0/1 (or true/false) treatment column and a numeric outcome.
- Covariates must be measured before the treatment. Leave covariateColumns empty to use every \
other column; set idColumn when the data has an ID, or the run fails on text IDs.
- If you are unsure of the column names, run it with your best guess: when a column is missing, \
the run fails with a message that lists the available columns. Fix the input and run again.
- The summary is the key-value store record OUTPUT. Individual effects are in the run's dataset.

How to answer:
- Report the adjusted ATE with its confidence interval, in the outcome's units (or percentage \
points for a 0/1 outcome), and say whether the interval includes 0.
- Compare it with the naive difference in `unadjusted_tests` when they differ.
- Repeat every item in `warnings` and explain what it means for the result.
- Use `ate`, not `cate_mean`, as the effect. Treat individual effects as exploratory.
- For observational data, say the estimate is causal only if all confounders are among the \
covariates. Results are statistical estimates, not medical, financial or legal advice."""


def mcp_client(token: str) -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "apify": {
                "transport": "streamable_http",
                "url": MCP_URL,
                "headers": {"Authorization": f"Bearer {token}"},
                "timeout": 60,
                "sse_read_timeout": 600,  # an Actor run can take a few minutes
            }
        }
    )


def text_of(message) -> str:
    return getattr(message, "text", None) or str(message.content)


async def main() -> int:
    ap = argparse.ArgumentParser(description="Treatment effect agent over the Apify MCP server")
    ap.add_argument("question", nargs="?", default=SAMPLE_QUESTION)
    ap.add_argument("--list-tools", action="store_true", help="list the MCP tools and exit")
    args = ap.parse_args()

    token = os.environ.get("APIFY_TOKEN")
    if not token:
        print("Set APIFY_TOKEN (Apify Console → Settings → API & Integrations).")
        return 1

    tools = await mcp_client(token).get_tools()
    if args.list_tools:
        for t in tools:
            print(f"- {t.name}: {(t.description or '').splitlines()[0][:110]}")
        return 0

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Set ANTHROPIC_API_KEY to run the agent.")
        return 1

    model = ChatAnthropic(model=MODEL, max_tokens=16000, output_config={"effort": "medium"})
    agent = create_agent(model, tools, system_prompt=SYSTEM_PROMPT)

    print(f"Question: {args.question}\n")
    result = await agent.ainvoke({"messages": [{"role": "user", "content": args.question}]})

    for msg in result["messages"]:
        for call in getattr(msg, "tool_calls", None) or []:
            print(f"→ {call['name']}({json.dumps(call['args'], ensure_ascii=False)[:300]})")
    print("\n" + text_of(result["messages"][-1]))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
