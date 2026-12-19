# CrashLens

A local crash-report categoriser with a browser interface and SQLite persistence. No API keys or external services are required.

## Demo

[Watch the CrashLens demo on Google Drive](https://drive.google.com/file/d/1UdT1lXp4NLdpcqcYDpQG8ECdC2WWu-9B/view?usp=sharing).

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

Reimporting `reports-week4.txt` after importing weeks 1–4 produces 0 new reports, 6,414 duplicates and 19 invalid reports. The replay is recorded in import history and leaves issue lifecycle states, current affected users and impact scores unchanged.

## Automated tests

Extract the supplied dataset separately and point `CRASHLENS_TEST_DATA` to the directory containing the four weekly report files.

```sh
export CRASHLENS_TEST_DATA="/path/to/data"
python3 -m unittest discover -v
```

The dataset-dependent regression test is skipped when `CRASHLENS_TEST_DATA` is unset or empty. A nonempty path that lacks the weekly files causes the test to fail. With the supplied dataset configured, verification reported **10 passed, 0 failures and 0 skipped**.

## Evaluation

```sh
python3 evaluate.py /path/to/data/labelled-sample.txt
```

Evaluation used 500 supplied labelled reports. The labels were used only to score predictions. Hybrid matching trades a small amount of precision for improved recall.

| Approach | Precision | Recall | F1 Score |
| -------- | --------- | ------ | -------- |
| Raw      | 100%      | 16.40% | 28.17%   |
| Exact    | 100%      | 74.54% | 85.42%   |
| Hybrid   | 94.02%    | 87.23% | 90.50%   |

See [evaluation.json](evaluation.json) for the full results.

## Assumptions

Files arrive in chronological import order; status uses import sequence rather than timestamps. Import attempts that contain duplicates and add no reports appear in import history without advancing the reporting period. Timestamps must include a timezone; stack traces must contain at least one Java-style `at` frame. Unknown users do not contribute to user counts. The browser accepts files up to 100 MB; the CLI streams input without that limit. This is a single-user local tool, not a public production service.

## Environment and AI disclosure

CrashLens was developed and tested on Linux with Python 3. Final verification also ran on macOS with Python 3.12.

ChatGPT and Codex assisted with implementation, algorithm selection, debugging, testing and documentation. The candidate manually ran the application, imported the datasets, executed the tests and reproduced the evaluation results. No LLM is used at runtime.
