# eval: answer quality

Run every command from the repository root. The evaluation needs the database running and an
`OPENAI_API_KEY`; every run costs tokens.

## Run the evaluation

```bash
uv run python -m eval.run_eval                              # every case
uv run python -m eval.run_eval --category progi_punktowe    # one category
uv run python -m eval.run_eval --only prog-informatyka-2025 --verbose
uv run python -m eval.run_eval --no-judge                   # skip the LLM judges (faster, cheaper)
```

The evaluation asks the agent every question in `eval/benchmark.yaml` (hand-written questions with
verified answers) and scores each answer in two layers:

1. **Tool calls**, checked by code: did the agent call the right tools, and did they return the
   right data?
2. **The answer**, checked by a second LLM (the "judge"): is every claim backed by the data the
   agent received (_faithfulness_ — this is the hallucination check), and is the answer right
   compared to the reference (_correctness_)?

The console shows a summary; the full report, with every answer and tool call, is saved to
`eval/results/`, named by date and what was run (e.g. `2026-10-31_09-42-00_category-dopytania.json`).

## Check the judges

The judge is a model too, so it is checked separately:

```bash
uv run python -m eval.calibrate_judges              # every calibration item once
uv run python -m eval.calibrate_judges --repeat 3   # judges are not deterministic
```

`eval/judge_calibration.yaml` holds answers whose right score is known — mostly broken on purpose
(an invented number, a wrong hour, a value from another row), plus correct ones that must not be
punished. The command reports how many broken answers the judges caught and whether any correct
answer was scored 0. No database is needed.

## Checks without a model

```bash
uv run python -m eval.check_leakage            # no benchmark value in any prompt
uv run python -m eval.check_prompt_formatting  # the judges' prompts fill in correctly
```

`check_leakage` checks that no prompt, tool description or judge schema contains a value or
question from the benchmark or the calibration set — a prompt holding the answers would turn the
evaluation into a memory test. It exits with an error and lists every match.
`check_prompt_formatting` builds the judges' prompts without calling a model, to catch a template
that breaks, or one that silently leaves out an input such as the answer being judged.

Neither needs a database or an API key, so both run in CI on every push
(`.github/workflows/checks.yml`, status badge in the main README), together with a check that `uv.lock`
is up to date and that every module imports.
