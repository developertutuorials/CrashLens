# CrashLens

A local crash-report categoriser with a browser interface and SQLite persistence. No API keys or external services are required.

## Run

Install Python 3.10 or newer. From this directory:

```sh
python3 app.py
```

Open http://127.0.0.1:8000. Extract the supplied dataset separately, select `reports-week1.txt`, click Import file, and repeat for weeks 2–4 in order. Click an issue to see timestamps, releases, an example trace and all associated reports (50 per page). Reset state clears all data. Closing and reopening the server retains data in `crashlens.sqlite`.

Alternatively, import via terminal (use a fresh database or reset first):

```sh
python3 app.py --import-files /path/to/data/reports-week1.txt /path/to/data/reports-week2.txt /path/to/data/reports-week3.txt /path/to/data/reports-week4.txt
python3 app.py
```

Run tests and evaluation:

```sh
python3 -m unittest -v
python3 evaluate.py /path/to/data/labelled-sample.txt
```

The dataset is intentionally not included in this repository. The evaluation labels are used only to score predictions. `evaluation.json`, `run-results.txt` and `test-results.txt` record local execution results.

## Assumptions

Files arrive in chronological import order; status uses import sequence rather than timestamps. A repeated file is treated as another import, with duplicate reports excluded. Timestamps must include a timezone; stack traces must contain at least one Java-style `at` frame. Unknown users do not contribute to user counts. The browser accepts files up to 100 MB; the CLI streams input without that limit. This is a single-user local tool, not a public production service.

## Environment and AI disclosure

Developed and tested in a Linux environment with Python 3. The implementation, tests and documentation were generated with assistance from ChatGPT, including dataset analysis and algorithm selection. The candidate should review the code, reproduce the results and add any further AI usage or changes before submission. No LLM is used at runtime.
