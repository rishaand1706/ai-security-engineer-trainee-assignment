"""Build the assignment PDF in the HTI lab-report layout: rerun the scripts, then HTML -> headless Chrome.

    /opt/anaconda3/bin/python report/build_report.py

Every run output and number in the prose comes from a fresh run of the three tasks and the tests.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = HERE / "figures"
OUT_HTML = HERE / "Rishaan_Damani_Technical_Assignment.html"
OUT_PDF = ROOT / "Rishaan_Damani_Technical_Assignment.pdf"
REPO = "github.com/rishaand1706/ai-security-engineer-trainee-assignment"
DELIVER = Path.home() / "Desktop/workspace/technical-assignment/Rishaan_Damani_Technical_Assignment.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PY = sys.executable

CSS = """
@font-face { font-family: LMRoman; src: url(fonts/lmroman10-regular.otf); }
@font-face { font-family: LMRoman; src: url(fonts/lmroman10-bold.otf); font-weight: bold; }
@font-face { font-family: LMRoman; src: url(fonts/lmroman10-italic.otf); font-style: italic; }
@font-face { font-family: LMRoman; src: url(fonts/lmroman10-bolditalic.otf); font-weight: bold; font-style: italic; }
@font-face { font-family: LMMono; src: url(fonts/lmmono10-regular.otf); }
@page { size: A4; margin: 18mm 18mm 20mm 18mm; }
body { font-family: LMRoman, 'Latin Modern Roman', serif; font-size: 10pt; line-height: 1.3; color: #000; }
.titleblock { text-align: center; margin-top: 6mm; }
.titleblock h1 { font-size: 19.5pt; font-weight: bold; line-height: 1.22; margin: 0 0 16pt 0; }
.titleblock .author { font-size: 12pt; margin-bottom: 3pt; }
.titleblock .affil { font-size: 10.3pt; line-height: 1.35; }
.titleblock .date { font-size: 12pt; margin-top: 14pt; }
.abstract { margin: 20pt 13mm 0 13mm; font-size: 9pt; line-height: 1.3; }
.abstract h4 { text-align: center; font-size: 10pt; margin: 0 0 5pt 0; }
.abstract p { text-align: justify; }
.kpis { display: flex; border-top: 0.9px solid #000; border-bottom: 0.9px solid #000;
        margin: 18pt 0 20pt 0; padding: 9pt 0 7pt 0; }
.kpi { flex: 1; text-align: center; }
.kpi .v { font-size: 15pt; font-weight: bold; }
.kpi .l { font-size: 8pt; line-height: 1.3; margin-top: 4pt; }
h2 { font-size: 15pt; font-weight: bold; margin: 20pt 0 8pt 0; break-after: avoid; }
h3 { font-size: 12pt; font-weight: bold; margin: 14pt 0 5pt 0; break-after: avoid; }
h2 .n { display: inline-block; min-width: 1.9em; }
h3 .n { display: inline-block; min-width: 2.7em; }
p { margin: 0; text-align: justify; hyphens: auto; }
p + p { text-indent: 1.5em; }
.answer { border: 0.8px solid #000; padding: 7pt 9pt; margin: 9pt 0 11pt 0; break-inside: avoid; }
.answer p { text-indent: 0 !important; }
figure { margin: 11pt 0 11pt 0; break-inside: avoid; text-align: center; }
figcaption { font-size: 8.5pt; text-align: left; margin: 5pt 5% 0 5%; line-height: 1.3; }
.tbl { break-inside: avoid; margin: 10pt 0 11pt 0; }
.tcap { font-size: 8.5pt; margin: 0 5% 6pt 5%; line-height: 1.3; text-align: left; }
table { border-collapse: collapse; margin: 0 auto; font-size: 8.5pt;
        border-top: 1.1px solid #000; border-bottom: 1.1px solid #000; }
th { font-weight: bold; border-bottom: 0.6px solid #000; padding: 3pt 7pt; text-align: center; }
td { padding: 2.2pt 7pt; text-align: center; white-space: nowrap; }
td:first-child, th:first-child { text-align: left; }
td.wrap { white-space: normal; text-align: left; }
tr.sep td { border-top: 0.5px solid #000; }
ol, ul { margin: 4pt 0 7pt 0; padding-left: 17pt; }
li { margin: 2pt 0; text-align: justify; hyphens: auto; }
code { font-family: LMMono, monospace; font-size: 9.3pt; }
.listing-title { font-size: 11pt; font-weight: bold; font-style: italic; margin: 14pt 0 5pt 0; break-after: avoid; }
pre.listing { font-family: LMMono, monospace; font-size: 6.9pt; line-height: 1.2; white-space: pre-wrap;
              border: 0.8px solid #000; padding: 7pt 9pt; margin: 0 0 6pt 0; }
.refs { font-size: 9pt; padding-left: 18pt; }
.refs li { margin: 3pt 0; text-align: left; }
.pb { break-before: page; }
.small { font-size: 8.5pt; }
"""
CSS += """
a { color: #000; text-decoration: none; }
a.u { border-bottom: 0.5px dotted #000; }
.out-title { font-size: 9pt; font-style: italic; margin: 8pt 0 3pt 0; break-after: avoid; }
pre.listing.out { font-size: 7.2pt; break-inside: avoid; }
table.full { width: 100%; }
td.wrap { line-height: 1.28; vertical-align: top; }
td.top { vertical-align: top; }
.byline { font-size: 9.5pt; margin-top: 4pt; }
ul.tight li, ol.tight li { margin: 1.5pt 0; }
"""


# ---------------------------------------------------------------- run everything once
def run(args: list[str]) -> str:
    res = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True, timeout=180)
    if res.returncode != 0:
        raise SystemExit(f"{' '.join(args)} failed:\n{res.stdout}\n{res.stderr}")
    return (res.stderr + res.stdout).strip("\n")


def runs() -> dict:
    tmp = Path(tempfile.mkdtemp())
    FIG.mkdir(exist_ok=True)
    o = {}
    t1 = ["task1_books_api_to_sqlite.py", "--query", "artificial intelligence", "--limit", "15", "--db", str(tmp / "b.db")]
    o["t1"], o["t1b"] = run(t1), run(t1)
    o["t2"] = run(["task2_scores_api_chart.py", "--out", str(FIG / "student_averages.png")])
    t3 = ["task3_csv_to_sqlite.py", "data/users.csv", "--db", str(tmp / "u.db"), "--rejects", str(tmp / "r.csv")]
    o["t3"], o["t3b"] = run(t3), run(t3)
    o["tests"] = run(["-m", "pytest", "-v", "-p", "no:cacheprovider", "tests"])
    shutil.rmtree(tmp)
    return o


def numbers(o: dict) -> dict:
    """Pull every number the prose quotes out of the run outputs, and check the claims about them."""
    n = {}
    n["books"] = int(re.search(r"(\d+) books in the database", o["t1"]).group(1))
    n["books_rerun"] = int(re.search(r"(\d+) books in the database", o["t1b"]).group(1))
    n["fetched"], n["valid"], n["skipped"] = map(int, re.search(r"fetched (\d+) records, (\d+) valid, (\d+) skipped", o["t1"]).groups())
    assert n["books"] == n["books_rerun"], "rerun of task 1 added rows"
    m = re.search(r"Class average \(all (\d+) scores\): ([\d.]+)", o["t2"])
    n["n_scores"], n["class_avg"] = int(m.group(1)), m.group(2)
    deltas = re.findall(r"^\S+\s+[\d.]+\s+([+-][\d.]+)$", o["t2"], flags=re.M)
    n["students"], n["above"] = len(deltas), sum(d.startswith("+") for d in deltas)
    m = re.search(r"rows read (\d+) \| inserted (\d+) \| duplicates skipped (\d+) \| rejected (\d+)", o["t3"])
    n["rows"], n["ins"], n["dup"], n["rej"] = map(int, m.groups())
    m = re.search(r"inserted (\d+) \| duplicates skipped (\d+)", o["t3b"])
    n["ins2"], n["dup2"] = map(int, m.groups())
    assert n["ins2"] == 0, "rerun of task 3 inserted rows"
    n["tests"] = int(re.search(r"(\d+) passed", o["tests"]).group(1))
    assert "failed" not in o["tests"]
    return n


def tidy_tests(out: str) -> str:
    keep = [l for l in out.splitlines() if "PASSED" in l or "passed" in l]
    return "\n".join(re.sub(r"\s+\[\s*\d+%\]$", "", l.replace("tests/test_tasks.py::", "")) for l in keep)


# ---------------------------------------------------------------- helpers
def listing(title: str, text: str, cls: str = "listing") -> str:
    return f'<div class="out-title">{html.escape(title)}</div><pre class="{cls}">{html.escape(text)}</pre>'


def code_block(title: str, rel: str) -> str:
    src = (ROOT / rel).read_text()
    return (f'<div class="listing-title">{html.escape(title)}</div>'
            f'<pre class="listing">{html.escape(src)}</pre>')


def table(head: list[str], rows: list[list[str]], cap: str, cls: str = "full", wrap=()) -> str:
    th = "".join(f"<th>{h}</th>" for h in head)
    body = ""
    for r in rows:
        body += "<tr>" + "".join(
            f'<td class="{"wrap" if i in wrap else "top"}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
    return f'<div class="tbl"><div class="tcap">{cap}</div><table class="{cls}"><tr>{th}</tr>{body}</table></div>'


def link(url: str, text: str | None = None) -> str:
    return f'<a class="u" href="https://{url}">{html.escape(text or url)}</a>'


def fig(name: str, caption: str, width: str = "100%") -> str:
    return f'<figure><img src="{FIG}/{name}" style="width:{width}"><figcaption>{caption}</figcaption></figure>'


# ---------------------------------------------------------------- Figure 2: chatbot architecture (vector)
def arch_svg() -> str:
    W, H = 124, 72
    c1, c2, c3, c4, c5 = 86, 233, 380, 527, 674
    rA, rB, rC = 44, 180, 292
    ink, quiet, accent = "#0b0b0b", "#52514e", "#2a78d6"
    s = []

    def box(cx, y, name, l1, l2, main=False):
        fill = f'fill="{accent}" fill-opacity="0.10"' if main else 'fill="none"'
        stroke = f'stroke="{accent}" stroke-width="1.6"' if main else f'stroke="{ink}" stroke-width="0.9"'
        s.append(f'<rect x="{cx - W / 2}" y="{y}" width="{W}" height="{H}" rx="6" {fill} {stroke}/>')
        s.append(f'<text x="{cx}" y="{y + 24}" text-anchor="middle" font-size="13" font-weight="bold" fill="{ink}">{name}</text>')
        for k, line in enumerate((l1, l2)):
            s.append(f'<text x="{cx}" y="{y + 42 + 16 * k}" text-anchor="middle" font-size="11.5" fill="{quiet}">{line}</text>')

    def path(d):
        s.append(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="0.9" marker-end="url(#arr)"/>')

    mid = rA + H / 2
    for a, b in ((c1, c2), (c2, c3), (c3, c4), (c4, c5)):
        path(f"M{a + W / 2} {mid}H{b - W / 2}")
    path(f"M{c5} {rA}V26H{c1}V{rA}")
    y_join = rA + H + 32
    path(f"M{c2} {rB}V{y_join}H{c3 - 24}V{rA + H}")
    path(f"M{c3} {rB}V{rA + H}")
    path(f"M{c4} {rB}V{y_join}H{c3 + 24}V{rA + H}")
    path(f"M{c3} {rC}V{rB + H}")
    path(f"M{c1 + W / 2} {rC + H / 2}H{c2 - W / 2}")
    path(f"M{c2 + W / 2} {rC + H / 2}H{c3 - W / 2}")
    s.append(f'<text x="{c3}" y="18" text-anchor="middle" font-size="11.5" font-style="italic" fill="{quiet}">answer streams back to the user</text>')

    box(c1, rA, "Chat UI", "web or mobile", "streams tokens")
    box(c2, rA, "Gateway", "auth, quotas", "input guardrails")
    box(c3, rA, "Orchestrator", "builds prompt", "plans tool calls", main=True)
    box(c4, rA, "LLM", "hosted or local", "fallback model")
    box(c5, rA, "Output checks", "citations, PII", "policy filters")
    box(c2, rB, "Memory", "chat history", "user profile")
    box(c3, rB, "Retriever", "hybrid search", "plus a reranker")
    box(c4, rB, "Tools", "APIs and SQL", "function calls")
    box(c1, rC, "Sources", "documents, FAQs", "tickets, DBs")
    box(c2, rC, "Ingestion", "parse and chunk", "embed, upsert")
    box(c3, rC, "Vector DB", "embeddings plus", "keyword index")
    s.append(f'<text x="24" y="{rC + H + 20}" font-size="11.5" font-style="italic" fill="{quiet}">Offline: re-runs whenever a source document changes</text>')
    band = rC + H + 36
    s.append(f'<rect x="24" y="{band}" width="712" height="54" rx="6" fill="#f0efeb" stroke="{ink}" stroke-width="0.9"/>')
    s.append(f'<text x="40" y="{band + 22}" font-size="13" font-weight="bold" fill="{ink}">Observability and evaluation</text>')
    s.append(f'<text x="40" y="{band + 41}" font-size="11.5" fill="{quiet}">Every step above is traced; a golden question set and user '
             f'feedback gate each prompt, model or index change.</text>')
    height = band + 54 + 6
    return (f'<svg viewBox="0 0 760 {height}" width="100%" style="font-family: LMRoman, serif" role="img" '
            f'aria-label="LLM chatbot architecture"><defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{ink}"/>'
            f'</marker></defs>{"".join(s)}</svg>')


# ---------------------------------------------------------------- the document
def build() -> None:
    o = runs()
    n = numbers(o)
    t2_out = re.sub(r"Chart saved to .*", "Chart saved to output/student_averages.png", o["t2"])
    t1b_tail = "\n".join(o["t1b"].splitlines()[-1:])
    t3b_head = o["t3b"].splitlines()[0]

    kpis = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in [
        (n["books"], f"books fetched and stored;<br>a rerun adds {n['books_rerun'] - n['books']}"),
        (n["class_avg"], f"class average over {n['n_scores']} scores;<br>{n['above']} of {n['students']} students at or above"),
        (f"{n['ins']} / {n['dup']} / {n['rej']}", "users inserted / duplicates<br>skipped / rows rejected"),
        (f"{n['tests']} of {n['tests']}", "tests pass across<br>the three tasks"),
    ])

    links = table(["Asked for", "Link", "Why this one"], [
        ["Most complex Python code",
         link("github.com/eshentials/Deep-RL-For-Dynamic-Portfolio-Strategy/tree/risk-budget-controller",
              "Deep-RL portfolio study, branch risk-budget-controller"),
         "5,600+ lines across 56 files, all 25 commits mine: point-in-time data pipeline, PPO walk-forward "
         "training, pre-registered test gates"],
        ["Most complex database code",
         link("github.com/rishaand1706/f1-race-control/blob/main/corpus/build_index.py", "F1 Race Control Copilot: corpus/build_index.py")
         + "<br>" + link("github.com/rishaand1706/f1-race-control/blob/main/engine/retrieve.py", "engine/retrieve.py"),
         "DuckDB used as document store and vector store at once, with similarity scored in SQL"],
        ["Project I am proud of", link("github.com/rishaand1706/f1-race-control"),
         "A RAG system with measurable ground truth, built and evaluated stage by stage"],
        ["Code for Problem Statement 1", link(REPO) + "<br>and Appendix A of this document",
         "Full source of the three tasks, the sample API, the tests and this document's builder"],
        ["Resume", "Attached with this document", "Latest version"],
    ], "<b>Table 1.</b> Every link the assignment asks for.", wrap=(1, 2))

    ratings = table(["Area", "Rating", "Evidence"], [
        ["LLM", "<b>A</b>",
         f"{link('github.com/rishaand1706/f1-race-control', 'F1 Race Control Copilot')}: RAG over 3,764 passages with local "
         "models, citation binding, and an agent whose guardrails run in code. An LLM equity-research report generator "
         "deployed as a web app. Coursework profiling LLM inference (KV cache, batching, serving) on an NVIDIA L4. A team "
         "project distilling a fine-tuned T5-Base detoxifier into T5-Small. Scope: I have not pre-trained a large model or "
         "fine-tuned one at scale."],
        ["Deep Learning", "<b>A</b>",
         f"{link('github.com/rishaand1706/walker2d-ppo-onnx', 'Walker2d PPO to ONNX')}: policy exported to a 35 KB ONNX graph "
         "with the normaliser folded in, 9.6&times; faster than the training stack, plus behaviour cloning and TD3+BC "
         "written in plain PyTorch. A CNN facial-expression classifier; a tensor-core (WMMA) tiled matrix multiply in CUDA."],
        ["AI", "<b>A</b>",
         "PPO controllers for robot locomotion and portfolio risk, each with multi-seed, walk-forward or randomised-physics "
         "evaluation. A tool-using agent built on Semantic Kernel with OpenTelemetry traces."],
        ["ML", "<b>A</b>",
         f"{link('github.com/rishaand1706/contract-year-effect', 'Contract-year effect study')}: matched comparison over about "
         "1,000 footballer seasons with robustness checks. Cross-corpus affect recognition with calibration and abstention; "
         "EEG, ECG and gaze load classifiers."],
    ], "<b>Table 2.</b> Self-rating on the scale A = can code independently, B = can code under supervision, "
       "C = little or no understanding.", wrap=(2,))

    components = table(["Component", "Job", "Decision that matters most"], [
        ["Chat UI", "Takes the question, streams the answer token by token",
         "Streaming: users tolerate a slow answer far better than a blank screen"],
        ["Gateway", "Authentication, rate limits, input guardrails",
         "Screen for prompt injection, personal data and off-topic requests before spending a model call"],
        ["Orchestrator", "Rewrites the question using chat history, decides whether to retrieve, call a tool or answer "
         "directly, assembles the prompt within the token budget",
         "Keep the control flow in code; let the model choose only where choice is needed"],
        ["Memory", "Recent turns verbatim, older turns summarised, optional user profile",
         "What to forget: long histories cost tokens and dilute the prompt"],
        ["Retriever", "Hybrid vector plus keyword search, metadata filters (permissions, dates), then a reranker",
         "Filter before ranking, so a user never retrieves a document they may not see"],
        ["Ingestion and vector DB", "Parse, chunk, embed and upsert documents with metadata; re-index when a source changes",
         "Chunk on document structure (sections, clauses), not fixed character counts"],
        ["Tools", "Live data through function calling: order status, account balance, SQL over approved views",
         "Validate every argument; tools get allow-lists, not open database access"],
        ["LLM", "Generates the answer",
         "Route easy questions to a small, cheap model and hard ones to a large one; keep a fallback provider"],
        ["Output checks", "Ties each claim to a retrieved source, redacts personal data, applies policy",
         "When nothing retrieved supports an answer, say so instead of guessing"],
        ["Observability and evaluation", "Traces, latency and cost per request; a golden question set; user feedback",
         "No prompt, model or index change ships unless the golden set holds"],
    ], "<b>Table 3.</b> What each component of Figure 2 does, and the design decision that matters most for it.",
       wrap=(0, 1, 2))

    options = table(["System", "What it is", "Best fit", "Watch out for"], [
        [link("github.com/pgvector/pgvector", "pgvector"),
         "Postgres extension: HNSW and IVFFlat indexes; L2, inner-product and cosine distance; works with Postgres "
         "full-text search for hybrid queries",
         "Teams already on Postgres; data that needs joins, transactions and row-level permissions",
         "Indexed columns capped at 2,000 dimensions (4,000 as <code>halfvec</code>); very selective filters need "
         "iterative index scans"],
        [link("qdrant.tech/documentation/concepts/filtering/", "Qdrant"),
         "Dedicated vector database; payload indexes let its planner choose between HNSW and a full scan per filter",
         "Heavy filtered search at high volume; memory savings via scalar, binary or product quantisation",
         "A second datastore: permissions and metadata must be copied in and kept in sync"],
        [link("milvus.io/docs/index.md", "Milvus"),
         "Distributed vector database with many index types (FLAT, IVF variants, HNSW with quantisation, SCANN)",
         "Hundreds of millions of vectors and more, scaled across nodes", "Heavier to operate than a single service"],
        ["Pinecone", "Fully managed vector service", "Teams that want no infrastructure work",
         "Data leaves your database; residency and cost need review"],
        ["Weaviate", "Open-source vector database with built-in keyword plus vector hybrid search",
         "Hybrid search with little glue code", "Another system to run and secure"],
        ["Chroma", "Lightweight embedded store", "Prototypes and notebooks", "Not built for multi-tenant production"],
        [link("github.com/facebookresearch/faiss", "FAISS"), "A library for similarity search and clustering, not a database",
         "Raw speed inside your own service; research", "No persistence, filtering or access control of its own"],
    ], "<b>Table 4.</b> Vector search options compared. Rows with links are drawn from each project's own documentation "
       "(Sources); the others are general characterisations.", wrap=(0, 1, 2, 3))

    users_csv = (ROOT / "data/users.csv").read_text().rstrip("\n")

    body = f"""
<div class="titleblock">
<h1>Technical Assignment Responses:<br>Python and SQLite Tasks, LLM Chatbots<br>and Vector Databases</h1>
<div class="author">Rishaan Damani</div>
<div class="affil">B.Tech Computer Science and Artificial Intelligence, Plaksha University<br>{link(REPO)}</div>
<div class="date">December 2026</div>
</div>
<div class="abstract"><h4>Summary</h4>
<p>This document answers three problem statements. For Problem Statement 1, three tested Python scripts run end to end:
{n['books']} books fetched from the Open Library REST API are upserted into SQLite (a rerun adds none); student test
scores fetched from a JSON API give a class average of <b>{n['class_avg']}</b>, drawn as a bar chart; and a CSV import
inserts {n['ins']} users, skips {n['dup']} duplicate and rejects {n['rej']} bad rows with reasons. The links to my most
complex Python and database code point to a reinforcement-learning portfolio study and to the DuckDB store of my F1
Race Control Copilot. For Assignment 2, I rate myself A in LLM, Deep Learning, AI and ML, describe an LLM chatbot as a
pipeline of ten components around the model, and choose <b>PostgreSQL with pgvector</b> as the vector database for a
defined insurance problem because permissions and vectors then share one transaction. For Assignment 3, the project I am
proud of is the F1 Race Control Copilot, where filtered hybrid retrieval finds the cited regulation in the top five
<b>64.2%</b> of the time against 25.8% for plain vector search.</p></div>
<div class="kpis">{kpis}</div>

<h2><span class="n">1</span>Links at a glance</h2>
<p>Table 1 collects every link the assignment asks for. Everything in this document, including the Problem Statement 1
code, is in the repository {link(REPO)}; the code is also reproduced in full in Appendix A. Every run output shown in
Section 2 comes from a fresh run made while building this document.</p>
{links}

<h2><span class="n">2</span>Problem Statement 1: Python and SQLite tasks</h2>
<h3>2.1 Task 1: books from a REST API into SQLite</h3>
<p>The script queries the Open Library search API (no key needed), keeps each record's title, authors and first
publication year, stores the books in SQLite and prints them sorted by year. Of {n['fetched']} records fetched,
{n['valid']} were valid and {n['skipped']} skipped. A second run updates the same {n['books']} rows instead of adding
duplicates. Code: Appendix A.1.</p>
<ul class="tight">
<li><b>Retries with backoff</b> on 429 and 5xx responses, a timeout on every call, and a hard failure on a malformed
response rather than a silent empty table.</li>
<li><b>The API's own id is a UNIQUE key</b>, so the insert is an upsert (<code>ON CONFLICT ... DO UPDATE</code>): reruns
refresh rows and never duplicate them.</li>
<li><b>One transaction per save</b> and parameterised queries only: no string-built SQL, no half-written batches.</li>
<li>A <code>CHECK</code> on the year and an index on <code>publication_year</code>, the column the display sorts by.</li>
</ul>
{listing('Output 1. python task1_books_api_to_sqlite.py --query "artificial intelligence" --limit 15', o['t1'], 'listing out')}
{listing('Output 2. The same command again (last line)', t1b_tail, 'listing out')}

<h3>2.2 Task 2: test scores from an API, averages and a bar chart</h3>
<div class="answer"><p><b>Result.</b> The class average across all {n['n_scores']} scores is <b>{n['class_avg']}</b>, and
{n['above']} of the {n['students']} students score at or above it (Figure 1).</p></div>
<p>No public API publishes student test scores, so the repository includes <code>mock_scores_api.py</code>: a small
standard-library HTTP server that serves a {n['students']}-student sample dataset (Math, Science, English, out of 100) at
<code>/api/students</code>. The client is the same for any real endpoint; <code>--url</code> points it elsewhere. Code:
Appendices A.2 and A.3.</p>
<ul class="tight">
<li><b>Validation before arithmetic.</b> A missing name or a score outside 0 to 100 stops the run with the record
number, because one bad value would silently skew every average.</li>
<li><b>The class average is the mean of every recorded score</b>, not the mean of student averages. The two agree when
every student sits every subject and differ when some scores are missing.</li>
<li><b>The chart states its finding in the title</b>, draws the class average as a labelled reference line, and uses
colour for one meaning only: blue bars are at or above the average, grey bars below.</li>
</ul>
{fig('student_averages.png', '<b>Figure 1.</b> Average test score per student, sorted, with the class average as a dashed '
     'line. Saved by <code>task2_scores_api_chart.py</code> from the sample API.')}
{listing('Output 3. python task2_scores_api_chart.py', t2_out, 'listing out')}

<h3>2.3 Task 3: CSV of users into SQLite</h3>
<p>From a {n['rows']}-row CSV seeded with realistic mistakes (Output 4), the script inserts {n['ins']} clean users, skips
{n['dup']} duplicate and rejects {n['rej']} rows with a stated reason; a second run inserts {n['ins2']}. Code: Appendix
A.4.</p>
<ul class="tight">
<li><b>Clean, then validate, then insert.</b> Names are trimmed and inner spaces collapsed; emails are trimmed and
lower-cased before the format check.</li>
<li><b>The database enforces uniqueness</b>, not Python: <code>email</code> is <code>UNIQUE COLLATE NOCASE</code> and the
insert uses <code>ON CONFLICT DO NOTHING</code>, so duplicates inside the file and against earlier imports are both
caught. Counting <code>total_changes</code> gives the inserted versus skipped split.</li>
<li><b>Bad rows are kept, not dropped</b>: each goes to <code>rejected_rows.csv</code> with its line number and reason.</li>
<li><b>One transaction, fixed-size batches</b>: a large file streams through in 500-row <code>executemany</code> calls
instead of loading into memory, and a crash midway leaves the table as it was. <code>utf-8-sig</code> handles the
byte-order mark Excel writes.</li>
</ul>
{listing('Output 4. Input file data/users.csv', users_csv, 'listing out')}
{listing('Output 5. python task3_csv_to_sqlite.py data/users.csv', o['t3'], 'listing out')}
{listing('Output 6. The same command again (first line)', t3b_head, 'listing out')}

<h3>2.4 Tests</h3>
<p>The three tasks share a pytest suite of {n['tests']} tests: parsing, upsert idempotency, average arithmetic, range
validation, a live fetch from the local API that also draws the chart, the import counts with a rerun, and the
missing-column error (Appendix A.5).</p>
{listing('Output 7. python -m pytest -v', tidy_tests(o['tests']), 'listing out')}

<h2><span class="n">3</span>Most complex Python and database code</h2>
<h3>3.1 Python: reinforcement learning as a risk-budget controller</h3>
<p>A PPO agent sets portfolio exposure and rebalancing horizon on top of a risk-parity portfolio of Nifty 50 stocks,
tested walk-forward over 2019 to 2026 ({link('github.com/eshentials/Deep-RL-For-Dynamic-Portfolio-Strategy/tree/risk-budget-controller', 'branch risk-budget-controller')}).
The branch is mine: 25 commits, about 5,600 lines across 56 Python files. What makes it hard is that the code has to make
cheating impossible, not just unlikely:</p>
<ul class="tight">
<li><b>A point-in-time stock universe.</b> Index membership is rebuilt from archived, dated copies of NSE's own
constituents file, so the backtest never holds a stock before it joined the index (no survivorship bias). Demergers and
price-feed glitches are repaired from exchange data.</li>
<li><b>Code-level gates.</b> The training and test scripts refuse to score a test year until a signed, tagged protocol
exists, and a dedicated test fails if any feature can see the future.</li>
<li><b>A replication built to fail.</b> A second pre-registered study on the Nifty Next 50 did not reproduce the first
result, and the write-up reports that rather than the flattering number.</li>
</ul>
<h3>3.2 Database: the DuckDB store of the F1 Race Control Copilot</h3>
<p>DuckDB serves as both the document store and the vector store for 3,764 passages (868 stewards' decisions and 2,896
regulation chunks), in {link('github.com/rishaand1706/f1-race-control/blob/main/corpus/build_index.py', 'corpus/build_index.py')}
and {link('github.com/rishaand1706/f1-race-control/blob/main/engine/retrieve.py', 'engine/retrieve.py')}. The schema and
queries do work that is usually spread over three systems:</p>
<ul class="tight">
<li><b>Vectors live in the same row as their text.</b> Each passage row holds its text, 16 metadata columns and a
<code>FLOAT[768]</code> embedding; a separate vector file matched by position would be a foreign key nothing enforces.</li>
<li><b>Filter first, then rank, in SQL.</b> Each search narrows candidates by season, rulebook and the regulation issue
in force on the incident date (the 2026 sporting regulations were reissued five times in-season), then scores cosine
similarity with <code>array_inner_product</code> over that candidate set, and fuses it with BM25 by reciprocal rank
fusion.</li>
<li><b>Ground truth from nested JSON.</b> The evaluation queries the parsed decisions with <code>list_filter</code> and
<code>list_transform</code> to pull which article the stewards actually cited, then checks whether retrieval returns it.</li>
<li><b>Concurrency handled.</b> The FastAPI server runs searches on worker threads, so every query opens its own cursor
on a read-only connection.</li>
</ul>
<p>On 120 real decisions, filtered hybrid retrieval returns the cited article in the top five <b>64.2%</b> of the time
versus <b>25.8%</b> for plain vector search (an in-repository check, not a held-out evaluation). The repository's 85
tests pass.</p>

<h2><span class="n">4</span>Assignment 2: self-rating</h2>
<div class="answer"><p><b>Answer.</b> I rate myself <b>A</b> (can code independently) in all four areas. Each rating
rests on work I have built and can walk through line by line (Table 2).</p></div>
{ratings}

<h2><span class="n">5</span>Assignment 2: architecture of an LLM chatbot</h2>
<div class="answer"><p><b>Answer.</b> An LLM chatbot is a pipeline around the model, not the model alone: retrieval
grounds answers in the organisation's own data, guardrails sit on both sides of the model, and an evaluation loop decides
what ships.</p></div>
<p>A question flows left to right along the top row of Figure 2. The orchestrator pulls context from memory, retrieval
and tools; the bottom rows keep the index fresh and measure every change. Table 3 gives each component's job.</p>
<figure>{arch_svg()}<figcaption><b>Figure 2.</b> Every answer is grounded and checked before it reaches the user. Top row:
the request path. Middle row: the context the orchestrator assembles. Bottom: offline indexing and the evaluation loop
around everything.</figcaption></figure>
{components}
<h3>5.1 How I would build it</h3>
<ol class="tight">
<li><b>Define success first.</b> Collect 50 to 100 real questions with the expected answer and source document. This
golden set is the test suite for everything after.</li>
<li><b>Ship the naive version and measure it.</b> Fixed-size chunks, vector top-k, one prompt. Its failures show what
to fix.</li>
<li><b>Fix failures in order of cost to users.</b> Retrieval misses first (hybrid search, filters, reranking), then
unsupported answers (citation binding, refusals), then latency and cost (streaming, caching, model routing).</li>
<li><b>Add memory and tools only when the golden set shows a need</b>, each behind code-enforced limits.</li>
<li><b>Launch behind tracing and keep the loop running.</b> Every failed conversation that users flag becomes a new
golden-set question.</li>
</ol>
<p>Two lessons from my F1 project (Section 7) shaped this design: filtered hybrid search beat plain vector search by a
wide margin, and guardrails held only once they were enforced in code rather than requested in the prompt.</p>

<h2><span class="n">6</span>Assignment 2: vector databases</h2>
<p>A vector database stores embeddings (lists of numbers that encode meaning) and returns the stored items closest to a
query embedding, fast, while still doing what a database does: updates, deletes, filters, persistence and access
control.</p>
<h3>6.1 How it works</h3>
<ol class="tight">
<li><b>Embed.</b> A model turns each text chunk into a vector, for example 768 numbers. Texts with similar meaning land
close together.</li>
<li><b>Measure closeness.</b> Cosine similarity, dot product or Euclidean distance. With unit-length vectors, cosine and
dot product rank identically.</li>
<li><b>Search fast.</b> Exact search compares the query with every vector: 1 million 768-dimension vectors means about
768 million multiply-adds per query. Approximate nearest neighbour (ANN) indexes trade a little recall for large
speed-ups. <i>HNSW</i> walks a layered graph from coarse to fine: high recall and low latency, but memory-hungry.
<i>IVF</i> clusters the vectors and probes only the nearest few clusters: smaller and quicker to build, with recall set by
how many clusters are probed. <i>Quantisation</i> (scalar, binary, product) compresses each vector to cut memory, at some
cost in accuracy.</li>
<li><b>Filter.</b> Real queries carry conditions (this tenant, this year, documents this user may see). Filtering after
ranking can leave too few results; filtering before or during the index walk is what separates databases from bare
libraries.</li>
<li><b>Combine with keywords.</b> Embeddings miss exact identifiers (an article number, a product code). Hybrid search
fuses vector results with BM25 or full-text results, typically by reciprocal rank fusion.</li>
</ol>
<p>Small corpora do not need an ANN index at all. In my F1 project, 3,764 passages are scored exactly by one SQL
statement inside DuckDB; at that size an approximate index would add error for no gain.</p>
<h3>6.2 The options</h3>
{options}
<h3>6.3 Hypothetical problem: a policy and claims assistant for an insurer</h3>
<p>An Indian insurer wants a chatbot that answers staff questions from policy wordings, circulars and past claim notes.</p>
<ul class="tight">
<li><b>Size:</b> about 2 million chunks of 768 dimensions, growing about 5% a month.</li>
<li><b>Permissions:</b> 40 role and branch groups; a claims officer in Pune must never retrieve another branch's claim
notes.</li>
<li><b>Freshness:</b> circulars change daily, and a withdrawn document must stop appearing at once.</li>
<li><b>Constraints:</b> data stays in India; the company already runs PostgreSQL for customers and claims; retrieval
under 100 ms at the 95th percentile.</li>
</ul>
<h3>6.4 Choice: PostgreSQL with pgvector</h3>
<div class="answer"><p><b>Answer.</b> I would choose <b>PostgreSQL with pgvector</b>, because access control is the hard
requirement and it is safest when permissions and vectors sit in the same transaction.</p></div>
<ol class="tight">
<li><b>Permissions are enforced in the same query.</b> Row-level security or a join on the permissions table filters
candidates inside the similarity search. With a separate vector store, each chunk carries a copied permission list, and
a stale copy is a data leak.</li>
<li><b>Changes are transactional.</b> A new circular, its re-embedded chunks and the withdrawal of the old one commit
together or not at all, so a retracted document never lingers in search results.</li>
<li><b>The scale fits one database.</b> 2 million vectors at half precision is about 3 GB plus the HNSW graph, which fits
in memory on a single mid-size instance; read replicas absorb query volume.</li>
<li><b>Hybrid search without a second system.</b> Postgres full-text search covers clause numbers and policy codes; the
two ranked lists merge by reciprocal rank fusion in one SQL statement.</li>
<li><b>No new vendor.</b> The data stays in the company's existing database, region, backups and audit trail.</li>
</ol>
<p><b>What would change my mind.</b> Past tens of millions of vectors, or when tight per-branch filters make HNSW return
too few rows even with iterative scans, I would move retrieval to Qdrant for its filter-aware planner and quantisation,
and keep Postgres as the source of truth that feeds it.</p>

<h2><span class="n">7</span>Assignment 3: the project I am proud of</h2>
<div class="answer"><p><b>{link('github.com/rishaand1706/f1-race-control', 'F1 Race Control Copilot')}</b>
(github.com/rishaand1706/f1-race-control). When race control issues a message during a Formula 1 session, it retrieves
the regulation breached, the FIA penalty guideline and similar past stewards' decisions, and writes an explanation card
in which every claim carries a citation. It runs on local models at zero cost, and its accuracy is measurable because
every stewards' decision names the article it applied.</p></div>
<p><b>Why it is hard:</b></p>
<ol class="tight">
<li><b>One race, two clocks.</b> The timing feed reports a session on two clocks that disagree by about 200 seconds, and
the gap changes from session to session, so it has to be measured from shared events before any message can be matched
to an incident.</li>
<li><b>Close is wrong.</b> The card must cite the exact article the stewards applied, not a similar-sounding one: plain
vector search found it in the top five only 25.8% of the time, and season filters, a filter for the regulation issue in
force that day, and keyword fusion raised that to 64.2%.</li>
<li><b>Small models invent rules.</b> Told to search first, the agent skipped retrieval on all 120 test decisions and
cited an article it had never been shown in 63% of them; moving four guardrails from the prompt into code got all 120
cards to search, with no unretrieved article cited.</li>
</ol>

<h3>Sources</h3>
<ol class="refs">
<li>Open Library search API, openlibrary.org/search.json, queried by Task 1 on 13 December 2026.</li>
<li>pgvector README, {link('github.com/pgvector/pgvector')}: index types, distance operators, dimension limits,
iterative index scans, hybrid search with full-text search.</li>
<li>Qdrant documentation: filtering ({link('qdrant.tech/documentation/concepts/filtering/')}), indexing
({link('qdrant.tech/documentation/concepts/indexing/')}) and quantisation
({link('qdrant.tech/documentation/guides/quantization/')}).</li>
<li>Milvus index documentation, {link('milvus.io/docs/index.md')}.</li>
<li>FAISS README, {link('github.com/facebookresearch/faiss')}.</li>
</ol>

<h2 class="pb"><span class="n">A</span>Appendix: code for Problem Statement 1</h2>
<p>Python 3.10 or later; dependencies <code>requests</code>, <code>matplotlib</code> and <code>pytest</code>. Run from
the project folder: <code>python task1_books_api_to_sqlite.py</code>, <code>python task2_scores_api_chart.py</code>,
<code>python task3_csv_to_sqlite.py data/users.csv</code>, <code>python -m pytest -q</code>.</p>
{code_block('A.1  task1_books_api_to_sqlite.py', 'task1_books_api_to_sqlite.py')}
{code_block('A.2  mock_scores_api.py', 'mock_scores_api.py')}
{code_block('A.3  task2_scores_api_chart.py', 'task2_scores_api_chart.py')}
{code_block('A.4  task3_csv_to_sqlite.py', 'task3_csv_to_sqlite.py')}
{code_block('A.5  tests/test_tasks.py', 'tests/test_tasks.py')}
"""
    body = re.sub(r"<h3>(\d+\.\d+) (.*?)</h3>", r'<h3><span class="n">\1</span>\2</h3>', body)
    assert "—" not in body and "&mdash;" not in body, "em dash in the document"
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Rishaan Damani: Technical Assignment'
           f'</title><style>{CSS}</style></head><body>{body}</body></html>')
    OUT_HTML.write_text(doc)
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--print-to-pdf={OUT_PDF}", f"file://{OUT_HTML}"], check=True, capture_output=True)
    if DELIVER.parent.exists():  # the author's local submission folder; skipped elsewhere
        shutil.copyfile(OUT_PDF, DELIVER)
    print(f"wrote {OUT_PDF}\nnumbers: {n}")


if __name__ == "__main__":
    build()
