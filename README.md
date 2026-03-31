# Adversarial Dev - Website Generation Harness

A generator-evaluator harness inspired by [Anthropic's harness design pattern](https://www.anthropic.com/engineering/harness-design-long-running-apps). Give it a single prompt — it generates a website, evaluates it against quality criteria, and iterates until it passes.

## Architecture

```
User Prompt
  → Generator (Claude Agent SDK, writes HTML/CSS/JS)
  → Local HTTP server serves the site
  → Playwright captures a screenshot
  → Evaluator (Claude API + vision, scores against rubric)
  → Pass? → Done, site is live
  → Fail? → Feedback written to workspace → Generator tries again
```

### Agents

| Agent | Tech | Role |
|-------|------|------|
| **Generator** | Claude Agent SDK | Creates `index.html`, `style.css`, `script.js` in the workspace |
| **Evaluator** | Claude API + Vision | Reviews code + screenshot, scores on 4 dimensions, writes feedback |

### Evaluation Rubric (4 dimensions, each 1-10)

| Dimension | What it measures |
|-----------|-----------------|
| **Design Quality** | Coherent visual whole, layout consistency, visual hierarchy |
| **Originality** | Custom design decisions vs generic AI-generated templates |
| **Craft** | Typography, spacing, color harmony, contrast ratios |
| **Functionality** | Purpose fulfillment, usability, working interactions |

All dimensions must score **>= 7** to pass (configurable in `src/harness/config.py`).

## Workspace (File-Based Communication)

Agents communicate through a shared `workspace/` directory:

```
workspace/
├── config.json              # Original prompt, thresholds, model config
├── progress.json            # Current harness state
├── app/                     # Generated website (overwritten each iteration)
│   ├── index.html
│   ├── style.css
│   └── script.js
├── feedback/                # Evaluator feedback persisted per iteration
│   ├── iteration-1.json
│   ├── iteration-2.json
│   └── ...
└── screenshots/
    ├── iteration-1.png
    └── ...
```

The generator reads prior feedback from `feedback/iteration-N.json` to address issues raised by the evaluator.

## Setup

**Prerequisites:** Python 3.11+, an Anthropic API key.

```bash
# Clone the repo
git clone https://github.com/your-username/adversarial-dev-3.git
cd adversarial-dev-3

# Create venv and install dependencies
uv venv --python 3.12
uv pip install -e .

# Install Playwright's browser
.venv/bin/playwright install chromium

# Set your API key
echo 'ANTHROPIC_API_KEY=sk-ant-...' > .env
```

## Usage

```bash
.venv/bin/python -m harness.main "Build a minimalist portfolio website for a photographer"
```

Or activate the venv first:

```bash
source .venv/bin/activate
python -m harness.main "Build a minimalist portfolio website for a photographer"
```

After each iteration, the harness prints a live URL (e.g. `http://127.0.0.1:8765`) so you can preview the site in your browser. The server stays running until you press Ctrl+C.

## Configuration

Edit `src/harness/config.py` to adjust:

| Setting | Default | Description |
|---------|---------|-------------|
| `MAX_ITERATIONS` | 5 | Max generator-evaluator loops |
| `SCORE_THRESHOLD` | 7 | Minimum score (1-10) on each dimension to pass |
| `GENERATOR_MODEL` | `claude-sonnet-4-6` | Model for the generator agent |
| `EVALUATOR_MODEL` | `claude-sonnet-4-6` | Model for the evaluator |
| `SERVER_PORT` | 8765 | Local HTTP server port |

## Project Structure

```
src/harness/
├── main.py          # Orchestrator loop + CLI entry point
├── generator.py     # Generator agent (Claude Agent SDK)
├── evaluator.py     # Evaluator (Claude API + vision)
├── workspace.py     # File I/O for shared workspace
├── server.py        # Local HTTP server
├── screenshot.py    # Playwright screenshot capture
├── config.py        # Prompts, rubric, thresholds, constants
└── models.py        # Pydantic models (config, progress, evaluation)
```
