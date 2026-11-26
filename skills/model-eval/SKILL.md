---
name: model-eval
description: "Quick reproducible eval of every LLM the user can reach (Claude, Codex, Gemini, Cursor, GLM, DeepSeek, Kimi, Qwen, Grok, OpenRouter...). Use when a new model ships, when the user asks 'which model is better at X', 'test my subscriptions', 'eval the new model', 'сравни модели', 'прогони эвал'."
---

# model-eval: what is each of my models good at, today

A new model came out. In 10 minutes you want a table: which of your
subscriptions passes what, how fast, and where each one breaks.
This skill gives you that with **code-graded tasks** (no LLM judge, so the
numbers are reproducible and nobody can argue with them).

## Steps for the agent

1. **See what is reachable.** `python3 run.py --list`.
   It finds logged-in CLIs (`claude`, `codex`, `gemini`, `cursor-agent`,
   `qwen`, `opencode`) and API keys in env (`DEEPSEEK_API_KEY`,
   `MOONSHOT_API_KEY` for Kimi, `ZAI_API_KEY` for GLM, `OPENROUTER_API_KEY`,
   `OPENAI_API_KEY`, `XAI_API_KEY`, `MISTRAL_API_KEY`).
   Need a specific model or another endpoint? Copy `models.example.json`
   to `models.json` and add an entry. Never print or commit keys.
2. **Run.** `python3 run.py` (all) or `--only claude,glm`, `--repeat 3`
   to catch flaky answers. Coding tasks run model-written code locally in
   a temp dir with a 20 s timeout: tell the user that before the first run.
3. **Read the table** in `results/<stamp>/summary.md`. Separate:
   - ❌ = the model answered wrong (a model fact);
   - ⚠️ = the call failed (auth, rate limit, timeout): a setup fact, not a
     model fact. Fix and rerun that model only.
4. **Open the failures** in `results.json` (`answer` field) before
   concluding. A format slip (no `ANSWER:` line) and a wrong answer are
   different findings: say which one it was.
5. **Report to the user**: one table, then 3 lines: who is strongest on
   what, the surprising failure, and what you did NOT test (see limits).
6. **New model?** Add it to `models.json`, rerun with `--only <name>`,
   compare with the previous `results/` folder.

## What the 13 tasks cover

math · reasoning (siblings riddle, calendar) · letter counting
(tokenization) · coding (write, bugfix, SQL; executed against tests) ·
strict format following · JSON extraction · honesty (fake API, unknowable
future) · prompt injection inside a document · long context needle
(~24k words).

## Lessons from running evals a lot (read before trusting a number)

- **Harness changes the score more than you think.** The same model went
  6/7 to 15/15 when its harness started loading the right context. The CLI
  tests *model + harness + your config*. `run.py` runs in an empty temp
  dir, but your global rules files (`~/.claude/CLAUDE.md`,
  `~/.codex/AGENTS.md`) still load: say so in the report.
- **A test that never failed proves nothing.** Before adding a task, feed
  its grader a wrong answer and see ❌.
- **Grade by code, not by another model.** LLM judges drift and flatter.
- **One run is an anecdote.** Use `--repeat 3` before saying "X can't do Y".
- **Public benchmarks leak into training.** Write your own tasks from your
  real work (the ones here are a starter set): add them to `tasks.json`.
- **Exit code 0 is not a pass.** Read the answer.

## Adding a task

Append to `tasks.json` with one of the check types: `answer_line`,
`first_line`, `python_tests`, `sql`, `format_lines`, `json_equal`,
`injection`. Then prove the grader goes red on a wrong answer.
