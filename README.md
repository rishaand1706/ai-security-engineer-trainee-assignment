# AI Security Engineer Trainee: assignment submission

**Rishaan Damani** · B.Tech Computer Science and Artificial Intelligence, Plaksha University

The full written answers are in **[Rishaan_Damani_Technical_Assignment.pdf](Rishaan_Damani_Technical_Assignment.pdf)**
(16 pages). This repository also holds the code for Problem Statement 1 and the script that builds the PDF.

## Links asked for

| Asked for | Link |
| --- | --- |
| Most complex Python code | [Deep-RL portfolio study, branch `risk-budget-controller`](https://github.com/eshentials/Deep-RL-For-Dynamic-Portfolio-Strategy/tree/risk-budget-controller): about 5,600 lines across 56 files, all 25 commits mine |
| Most complex database code | [F1 Race Control Copilot: `corpus/build_index.py`](https://github.com/rishaand1706/f1-race-control/blob/main/corpus/build_index.py) and [`engine/retrieve.py`](https://github.com/rishaand1706/f1-race-control/blob/main/engine/retrieve.py): DuckDB as document store and vector store, similarity scored in SQL |
| Project I am proud of | [F1 Race Control Copilot](https://github.com/rishaand1706/f1-race-control) |

## Problem Statement 1: Python and SQLite

| Task | Script | Result of a real run |
| --- | --- | --- |
| 1. Books from a REST API into SQLite | [`task1_books_api_to_sqlite.py`](task1_books_api_to_sqlite.py) | 15 books from the Open Library search API upserted and printed; a rerun adds 0 rows |
| 2. Scores from an API, average, bar chart | [`task2_scores_api_chart.py`](task2_scores_api_chart.py) + [`mock_scores_api.py`](mock_scores_api.py) | Class average **75.36** over 36 scores; 6 of 12 students at or above it ([chart](report/figures/student_averages.png)) |
| 3. CSV of users into SQLite | [`task3_csv_to_sqlite.py`](task3_csv_to_sqlite.py) | From [`data/users.csv`](data/users.csv): 7 inserted, 1 duplicate skipped, 4 rejected with reasons; a rerun inserts 0 |

No public API publishes student test scores, so Task 2 ships `mock_scores_api.py`, a standard-library HTTP server for
the 12-student sample in [`data/students.json`](data/students.json). Pass `--url` to point the client at any endpoint
with the same JSON shape.

```bash
pip install -r requirements.txt
python task1_books_api_to_sqlite.py --query "artificial intelligence" --limit 15
python task2_scores_api_chart.py            # starts the local sample API and uses it
python task3_csv_to_sqlite.py data/users.csv
python -m pytest -q                         # 7 tests
```

Outputs (databases, chart, rejected rows) go to `output/`.

## Assignments 2 and 3 in brief

**Self-rating** (A = can code independently): LLM **A**, Deep Learning **A**, AI **A**, ML **A**. Evidence for each is
in Section 4 of the PDF.

**LLM chatbot architecture.** A chatbot is a pipeline around the model: chat UI, gateway with input guardrails,
orchestrator, memory, hybrid retriever with reranker, tools via function calling, the LLM, output checks, an offline
ingestion pipeline feeding the vector database, and an observability and evaluation loop that gates every change
(Section 5, with a diagram and a build plan).

**Vector databases.** How embeddings, ANN indexes (HNSW, IVF, quantisation), filtering and hybrid search work, a
comparison of pgvector, Qdrant, Milvus, Pinecone, Weaviate, Chroma and FAISS, and a choice for a defined problem: an
insurer's policy and claims assistant with 2 million chunks and 40 permission groups. Choice: **PostgreSQL with
pgvector**, because permissions and vectors then share one transaction (Section 6).

**Project I am proud of: [F1 Race Control Copilot](https://github.com/rishaand1706/f1-race-control).** Why it is hard:

1. The timing feed reports one session on two clocks about 200 seconds apart, with a gap that changes per session.
2. The card must cite the exact article the stewards applied: plain vector search finds it in the top 5 only 25.8% of
   the time; filters and keyword fusion raise that to 64.2%.
3. A small local model skipped search on all 120 test decisions and cited unseen articles in 63% of them until four
   guardrails moved from the prompt into code.

## Repository layout

```
task1_books_api_to_sqlite.py   Task 1
task2_scores_api_chart.py      Task 2 client: fetch, validate, average, chart
mock_scores_api.py             Task 2 sample API (standard library)
task3_csv_to_sqlite.py         Task 3
data/                          students.json (sample scores), users.csv (sample users)
tests/test_tasks.py            7 tests across the three tasks
report/build_report.py         Reruns everything and builds the PDF (headless Chrome)
report/fonts/                  Latin Modern fonts for the PDF (GUST Font License)
Rishaan_Damani_Technical_Assignment.pdf
```
