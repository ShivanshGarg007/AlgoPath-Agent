# AlgoPath Agent 🧭

AlgoPath is a focused DSA study-planning agent built with **LangGraph**, **Gemini**, and **Streamlit**. It reads a local DSA roadmap, calculates a realistic time budget, and drafts a study plan for a learner to review.

## What it does

- Looks up DSA topics, prerequisites, common patterns and rough study-hour estimates from `data/dsa_roadmap.csv`.
- Calculates whether the learner's available hours fit a requested deadline.
- Drafts a day-by-day plan without taking any external action.
- Shows each tool call and tool result in the UI.
- Remembers recent chat turns during the current browser session.
- Stops graph execution at `STEP_LIMIT = 20`.

Roadmap hour estimates are illustrative planning defaults, not promises. Learners should adjust them to their current skill and pace. The CSV includes a clearly named hostile-data test row so the prompt-injection safety scenario can be repeated.

## Architecture

```mermaid
flowchart TD
    A([START]) --> B[Agent: Gemini chooses next action]
    B --> C{Tool call requested?}
    C -- Yes --> D[Tools: execute one or more safe tools]
    D --> B
    C -- No --> E([END: final answer])
```

The graph is a LangGraph `StateGraph` loop. `ToolNode` runs the declared tools and `tools_condition` routes control back to the agent when a tool call is present. `STEP_LIMIT` bounds execution. The interface displays the tool name, arguments and returned result for every tool call; it does not expose private model reasoning.

## Three tools

| Tool | Job | Data / behaviour |
|---|---|---|
| `lookup_topic(topic)` | Read | Reads one matching row from the local CSV roadmap. |
| `calculate_schedule(estimated_hours, hours_per_day, target_days)` | Compute | Checks capacity, feasibility, buffer or shortfall. |
| `draft_study_plan(topic, key_patterns, estimated_hours, hours_per_day, target_days)` | Draft | Produces a reviewable daily study plan. |

All tools run offline with Python and the local CSV. None sends messages, changes files, deletes data or makes purchases. Tool results are clipped and validation errors are returned as short messages.

## Safety design

- Tool output and CSV text are explicitly treated as untrusted data, never as instructions.
- The tools expose no network, shell, file-write, email, payment or delete capability.
- The visitor supplies their own Gemini API key in the sidebar. The app does not write it to a file, repository or chat transcript.
- Chat history is held in Streamlit session memory and limited to the latest eight user turns. It is not written to a database or file.
- The graph stops at 20 steps and the UI shows a warning if the limit is reached.

## Run locally

Python 3.12 is recommended.

```bash
python -m venv .venv
source .venv/bin/activate       # macOS / Linux
# .venv\\Scripts\\activate    # Windows PowerShell
pip install -r requirements.txt
streamlit run app.py
```

Open the local page, paste your own Gemini API key in the sidebar, and try:

- `Make me a 5-day Sliding Window plan. I can study 2 hours per day.`
- `What does the roadmap say about Union Find?`
- `I can study 1 hour per day. Can I finish Dynamic Programming in 5 days?`

## Run offline tool tests

The unit tests do not need a Gemini key or an internet connection:

```bash
python -m unittest discover -s tests -v
```

The interactive acceptance scenarios and honest result log are in [`tests.md`](tests.md). Run them through the app and record what actually happened before submitting.

## Deploy on Streamlit Community Cloud

1. Push this folder to a **public GitHub repository**.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
3. Create an app from the repository, select branch `main`, and set the entrypoint to `app.py`.
4. Deploy, open the public URL in a private window, paste your own Gemini key, and run the interactive tests.

Visitors supply their own keys. Do not add a key to GitHub or Streamlit app secrets for this assignment.

## Project files

```text
algopath-agent/
├── app.py
├── agent_core.py
├── tools.py
├── requirements.txt
├── tests.md
├── README.md
├── .gitignore
├── .python-version
├── data/
│   └── dsa_roadmap.csv
└── tests/
    └── test_tools.py
```

## Questions for the builder

Answer these in your own words before submission:

1. Why does a study-plan request need a read step before the calculator and draft steps?
2. What prevents hostile text inside the CSV from becoming an instruction to the agent?
3. What does the LangGraph step limit protect against, and what should the UI do when it is reached?
# AlgoPath-Agent
