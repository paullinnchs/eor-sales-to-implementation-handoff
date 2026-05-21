# EOR Sales-to-Implementation Handoff Agent

An AI-powered workflow that automates the sales-to-implementation handoff for enterprise Employer of Record (EOR) engagements. The agent ingests a structured intake from Sales, generates a Slack-ready implementation brief with OpenAI, and routes a single source of truth to the cross-functional teams that own delivery.

## The Business Problem

Enterprise EOR deals fail at the seam between Sales and Delivery, not at the contract. A typical engagement touches five functions, each with different inputs, SLAs, and risk tolerances:

- **Sales** owns the customer relationship and commercial terms, but rarely captures payroll, compliance, or finance detail in a structured form.
- **Implementation** is expected to mobilize a project plan from a deal summary that is often a slide deck, an email thread, and a CRM record that disagree with each other.
- **Payroll** needs country calendars, pay cycles, benefits, and statutory contributions confirmed before the first cycle — gaps here translate directly into missed or incorrect payments.
- **Compliance** needs in-scope countries, worker classifications, and contract types validated against local employment law before any worker is onboarded.
- **Finance** needs forecasted spend, invoicing cadence, and currency exposure to set up billing and revenue recognition correctly.

When the handoff is informal, the cost shows up later: delayed go-lives, compliance escalations, payroll corrections, churn risk in the first 90 days, and implementation teams absorbing scope that was never priced. This project treats the handoff itself as the product — structured, AI-assisted, and broadcast to every function that needs to act on it.

## How the Workflow Works

1. **Structured intake.** Sales completes a JSON intake (`templates/handoff-intake-template.json`) covering customer, countries, worker count, estimated annual spend, target go-live, special requirements, known risks, and open items.
2. **AI brief generation.** `app/send_to_slack.py` loads the intake, renders the Slack summary template, and calls the OpenAI API with the prompt in `prompts/generate-handoff-brief.md`. The model returns an executive summary, key implementation risks, missing information, and recommended next actions. If `OPENAI_API_KEY` is unavailable or the call fails, the script falls back to a deterministic local brief so the handoff never blocks.
3. **Slack delivery.** The combined summary and brief are posted to the implementation channel via an incoming Slack webhook, putting PM, Compliance, Payroll, and Finance on the same page in a single message.
4. **Audit-friendly output.** Every run prints whether the brief was AI-generated or fallback, and `--dry-run` lets reviewers inspect the message before it is posted.

## Tech Stack

- **Python** — orchestration, intake parsing, templating, and Slack delivery
- **OpenAI API** — implementation brief generation (default model: `gpt-4o-mini`, configurable via `OPENAI_MODEL`)
- **Slack Webhooks** — incoming webhook for delivery to the implementation channel
- **JSON** — structured intake contract between Sales and the agent
- **uv** — Python environment and dependency management
- **GitHub** — source control, versioning, and portfolio hosting

## Business Value

- **Faster time-to-implementation.** A complete, structured brief lands in Slack the moment a deal closes, removing the lag between contract signature and project mobilization.
- **Fewer compliance and payroll escalations.** Surfacing risks, special requirements, and open items at handoff prevents avoidable issues in the first payroll cycle and during country onboarding.
- **Consistent quality across deals.** Every engagement is summarized against the same schema and prompt, regardless of which AE owns the account.
- **Cross-functional alignment in one message.** PM, Compliance, Payroll, and Finance read the same brief, eliminating the "what did Sales actually sell?" loop.
- **Scales without adding headcount.** The agent does the repetitive synthesis work, freeing Implementation Managers to focus on judgment calls and customer-facing setup.

## Screenshots

### Slack Output (Part 1)
![Slack Output](screenshots/slack-output-1.png)

### Slack Output (Part 2)
![Slack Output Part 2](screenshots/slack-output-2.png)

### Project Structure
![VS Code Project Structure](screenshots/vscode-project-structure.png)

### GitHub Repository
![GitHub Repository](screenshots/github-repo-overview.png)

## Repository Structure

```
eor_sales_to_implementation_handoff_starter/
├── app/
│   ├── send_to_slack.py              # Main agent: intake → AI brief → Slack
│   └── requirements.txt              # Python dependencies
├── prompts/
│   └── generate-handoff-brief.md     # OpenAI prompt for brief generation
├── slack/
│   └── handoff-summary-template.md   # Slack-ready summary template
├── templates/
│   └── handoff-intake-template.json  # Structured Sales intake schema
├── workflows/
│   └── sales-to-implementation-handoff.md  # End-to-end workflow doc
├── notes/                            # Engagement observations
├── screenshots/                      # Portfolio screenshots
├── .env.example                      # Required environment variables
├── pyproject.toml                    # uv project configuration
└── README.md
```

## How to Run

### Prerequisites
- Python 3.10+
- [uv](https://docs.astral.sh/uv/) installed
- An OpenAI API key
- A Slack incoming webhook URL for the target channel

### Setup
```bash
# 1. Clone the repository
git clone https://github.com/paullinnchs/eor-automation-lab.git
cd eor-automation-lab/eor_sales_to_implementation_handoff_starter

# 2. Create the environment and install dependencies
uv sync

# 3. Configure environment variables
cp .env.example .env
# Then edit .env and set:
#   OPENAI_API_KEY=sk-...
#   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
#   OPENAI_MODEL=gpt-4o-mini   # optional override
```

### Populate the intake
Edit `templates/handoff-intake-template.json` with the deal details (customer, countries, worker count, estimated spend, go-live, risks, open items).

### Preview the message (no Slack post)
```bash
uv run python app/send_to_slack.py --dry-run
```

### Post to Slack
```bash
uv run python app/send_to_slack.py
```

The script prints `Posted to Slack (200, brief source: ai|fallback)` on success.

## Future Enhancements

- **CRM integration.** Pull intake fields directly from Salesforce or HubSpot opportunity records to eliminate manual JSON editing.
- **Multi-channel routing.** Branch the brief by function — a Compliance-focused view to the Compliance channel, a Payroll-focused view to Payroll, and an executive summary to Finance.
- **Country-specific risk enrichment.** Augment the AI brief with a country knowledge base (statutory benefits, notice periods, classification rules) so risks are flagged with jurisdiction-level specificity.
- **Acknowledgement and SLA tracking.** Add Slack interactivity so each function can acknowledge the handoff, and track time-to-acknowledge as an implementation KPI.
- **Implementation plan generation.** Extend the agent to produce a draft project plan (milestones, owners, dependencies) directly from the intake.
- **Validation and guardrails.** Schema-validate the intake before AI generation, and add evals on the generated brief to catch hallucinated countries, dates, or worker counts.
- **Deployment.** Containerize and run on a scheduled trigger or as a webhook endpoint invoked when a CRM opportunity reaches Closed-Won.
