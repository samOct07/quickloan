"""Build a dependency-free, offline-capable HTML presentation for QuickLoan."""

from html import escape
from pathlib import Path

LEARNING_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = LEARNING_DIR / "quickloan-agent-learning.html"

SLIDES = [
    {
        "title": "A guided tour of QuickLoan",
        "eyebrow": "Building an agent",
        "cover": True,
        "points": [],
        "reflection": "A fictional training demo. Not a lender, financial advice, or a loan decision system.",
        "source": "Start with docs/learning/README.md",
    },
    {
        "title": "The learning journey",
        "points": [
            "Begin with an agent mental model, then follow one request through the graph.",
            "Learn state, conversation history, thread IDs, and checkpointing.",
            "See where model judgment ends and deterministic tools begin.",
            "Finish with retrieval, MCP, human review, testing, and safe extension.",
        ],
        "reflection": "Teaching approach: predict what the code does, inspect it, then verify with a test.",
        "source": "docs/learning/README.md",
    },
    {
        "title": "An agent is more than a prompt",
        "points": [
            "Model: interprets language and helps explain.",
            "Tool: a named capability such as query_rate or calculate_emi.",
            "Workflow: explicit control flow, state, and checks around the model.",
            "QuickLoan is a supervised workflow, not an open-ended autonomous agent.",
        ],
        "reflection": "Ask: which parts must be predictable, testable, and auditable?",
        "source": "quickloan/graph.py · quickloan/tools.py",
    },
    {
        "title": "The graph: explicit steps, one shared ending",
        "diagram": True,
        "points": [
            "The analyst classifies and routes; a specialist handles the request.",
            "Specialists converge on one compliance node before the graph ends.",
            "The model never chooses arbitrary Python functions or SQL.",
        ],
        "reflection": "Design decision: shared final checks reduce behavior drift between routes.",
        "source": "quickloan/graph.py",
    },
    {
        "title": "State makes the workflow conversational",
        "points": [
            "QuickLoanState carries the current message, stated facts, route, and response.",
            "MessagesState appends messages; ordinary state fields use partial updates.",
            "A thread_id selects a conversation; a checkpointer enables continuation and resume.",
            "A thread ID is not authentication, and persisted state is not automatically secure.",
        ],
        "reflection": "Ask: what should happen when a customer corrects an earlier stated CIBIL score?",
        "source": "quickloan/state.py · quickloan/web.py",
    },
    {
        "title": "Route safely: predictable first, model second",
        "points": [
            "Known patterns use deterministic routing rules.",
            "Ambiguous wording can fall back to structured LLM output.",
            "Validate the route against the finite allowed set before graph dispatch.",
            "Phrase guards are limited defense-in-depth, not a complete injection defense.",
        ],
        "reflection": "Design decision: model output is external input and must satisfy a contract.",
        "source": "quickloan/agents/policy.py · quickloan/agents/routing.py",
    },
    {
        "title": "Exact financial behavior belongs in code",
        "points": [
            "query_rate reads a fictional rate slab from SQLite.",
            "query_eligibility applies seeded rules in a stable order.",
            "calculate_emi performs deterministic arithmetic, including the zero-rate case.",
            "Tests assert values and tool order; the model explains but does not invent.",
        ],
        "reflection": "Ask: if a rate lookup is missing, should the assistant estimate one?",
        "source": "quickloan/tools.py · quickloan/agents/financial.py",
    },
    {
        "title": "RAG answers from retrieved evidence",
        "points": [
            "Ingest Markdown, split it into overlapping chunks, and store embeddings in Chroma.",
            "Retrieve likely passages and filter weak matches with a distance cutoff.",
            "Ask the model to answer from excerpts and retain source filenames.",
            "Retrieval can miss, mis-rank, or return stale evidence; it is not a truth guarantee.",
        ],
        "reflection": "Design decision: rates live in structured data, not in policy prose.",
        "source": "data/ingest.py · quickloan/retrieval.py",
    },
    {
        "title": "MCP is a tool transport boundary",
        "points": [
            "The MCP server exposes the same deterministic Python implementations.",
            "The graph can call tools through STDIO or directly for local debugging.",
            "One implementation avoids different financial rules across transports.",
            "MCP standardizes discovery and calls; it does not guarantee correctness.",
        ],
        "reflection": "Ask: what validation must still happen inside the tool server?",
        "source": "mcp_server.py · quickloan/mcp_client.py",
    },
    {
        "title": "Human review: pause is not handoff",
        "points": [
            "LangGraph interrupt pauses and returns a payload to the UI.",
            "The caller resumes the saved thread with a decision.",
            "This demo does not notify an officer or create a real support case.",
            "Only confirm a handoff after an approved support system acknowledges it.",
        ],
        "reflection": "Design decision: honest status messaging prevents false expectations.",
        "source": "quickloan/agents/review.py · quickloan/web.py",
    },
    {
        "title": "A shared compliance pass reduces drift",
        "points": [
            "All specialist routes converge on one deterministic response-check node.",
            "Known approval claims can be rewritten; unsupported numeric rates can be blocked.",
            "CIBIL and pre-qualification disclosures are handled in one shared location.",
            "Phrase checks are limited; the demo is not a regulatory compliance guarantee.",
        ],
        "reflection": "Ask: what kinds of implication can a keyword check fail to recognize?",
        "source": "quickloan/agents/compliance.py",
    },
    {
        "title": "Test the process; evaluate answer quality",
        "points": [
            "Offline pytest tests use fakes and temporary seeded databases.",
            "Process assertions verify routing and tool order, not only polished text.",
            "Golden evaluations measure broader behavior; hosted runs may incur cost.",
            "Use tests and evaluation together, and review failures before release.",
        ],
        "reflection": "Design decision: different validation methods answer different questions.",
        "source": "tests/ · data/evals/",
    },
    {
        "title": "Observability with a privacy boundary",
        "points": [
            "Latency and estimated provider cost help explain runtime behavior.",
            "Optional tracing sends an explicit metadata allowlist and redaction markers.",
            "Tracing still transfers data; review fields, destination, retention, and enablement.",
            "An estimate is not a provider bill; local demo storage is not production storage.",
        ],
        "reflection": "Ask: which data should never be included in an operational trace?",
        "source": "quickloan/agent.py · quickloan/observability.py",
    },
    {
        "title": "Your turn: extend one capability",
        "points": [
            "Define behavior and missing-data paths before changing code.",
            "Use a typed tool and deterministic implementation when exactness matters.",
            "Add a new route only when an existing specialist cannot own the capability.",
            "Add focused tests, run pytest, update docs, and review data boundaries.",
        ],
        "reflection": "Practice exercise and extension checklist are in docs/learning/08-guided-extension.md.",
        "source": "quickloan/agents/ · tests/",
    },
    {
        "title": "Takeaway",
        "points": [
            "Let the model interpret language; let code own exact rules and calculations.",
            "Make state, routing, data access, and failure paths visible.",
            "Treat model output as untrusted input and verify behavior with tests.",
            "Real bank integration needs approval, controls, and a real support workflow.",
        ],
        "reflection": "Continue with the written lessons. Official references are linked in each part.",
        "source": "docs/learning/README.md",
    },
]

STYLES = r"""
:root {
  color-scheme: light;
  --navy: #142844;
  --blue: #2b6599;
  --teal: #228984;
  --gold: #efb23d;
  --ink: #263140;
  --muted: #607085;
  --paper: #f5f7fa;
  --line: #dce4ec;
}
* { box-sizing: border-box; }
html, body { margin: 0; min-height: 100%; background: var(--navy); }
body {
  color: var(--ink);
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif;
}
button { font: inherit; }
.app { min-height: 100vh; display: grid; grid-template-rows: auto 1fr auto; }
.topbar {
  min-height: 58px; display: flex; align-items: center; gap: 12px;
  padding: 8px clamp(16px, 4vw, 46px); color: #fff;
}
.brand { font-size: 12px; font-weight: 800; letter-spacing: .13em; margin-right: auto; }
.topbar a, .topbar button, .control-button {
  color: inherit; background: transparent; border: 1px solid #ffffff55;
  border-radius: 8px; padding: 8px 12px; text-decoration: none; cursor: pointer;
}
.topbar a:hover, .topbar button:hover, .control-button:hover { background: #ffffff19; }
main { display: grid; place-items: center; padding: 8px clamp(12px, 3vw, 40px); }
.slide {
  display: none; position: relative; width: min(1180px, 100%); min-height: min(690px, 78vh);
  padding: clamp(26px, 5vw, 72px); background: var(--paper); border-radius: 20px;
  box-shadow: 0 28px 75px #07132566; overflow: auto;
}
.slide.active { display: flex; flex-direction: column; animation: arrive .22s ease-out; }
@keyframes arrive { from { opacity: .45; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
.slide.cover { color: white; background: linear-gradient(135deg, #142844, #234f78 72%, #228984); }
.eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: 12px; font-weight: 800; color: var(--teal); }
.cover .eyebrow { color: var(--gold); }
h1 { margin: 14px 0 24px; max-width: 960px; color: var(--navy); font-size: clamp(34px, 5vw, 62px); line-height: 1.04; }
.cover h1 { margin-top: auto; color: white; }
.cover .subtitle { color: #d5e4f2; font-size: clamp(18px, 2vw, 24px); max-width: 760px; }
.cover .disclaimer { margin-top: auto; color: #d5e4f2; font-size: 14px; }
.points { display: grid; gap: 16px; margin: 8px 0 24px; padding: 0; list-style: none; }
.points li { position: relative; padding: 15px 18px 15px 52px; border: 1px solid var(--line); border-radius: 12px; background: white; font-size: clamp(17px, 2vw, 23px); line-height: 1.38; }
.points li::before { content: ""; position: absolute; left: 20px; top: 22px; width: 12px; height: 12px; border-radius: 50%; background: var(--teal); box-shadow: 0 0 0 5px #2289841a; }
.reflection { margin-top: auto; padding: 16px 19px; border-left: 4px solid var(--gold); border-radius: 0 10px 10px 0; background: #fff6e3; color: #5e4b27; line-height: 1.45; }
.source { margin-top: 15px; color: var(--muted); font: 13px ui-monospace, SFMono-Regular, Menlo, monospace; }
.graph { display: grid; grid-template-columns: 1fr .35fr 1.1fr .35fr 1.1fr .35fr 1fr; gap: 10px; align-items: center; margin: 15px 0 24px; }
.node-column { display: grid; gap: 12px; }
.node { padding: 16px 10px; color: white; text-align: center; line-height: 1.35; border-radius: 12px; background: var(--teal); box-shadow: 0 6px 16px #14284418; }
.node.primary { background: var(--blue); }
.node.final { background: var(--navy); }
.node strong { display: block; font-size: 17px; }
.node small { display: block; margin-top: 3px; opacity: .86; }
.arrow { color: var(--muted); text-align: center; font-size: 30px; }
.controls {
  display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 15px;
  padding: 12px clamp(16px, 4vw, 46px) 18px; color: white;
}
.control-group { display: flex; align-items: center; gap: 8px; }
.control-button:disabled { opacity: .4; cursor: not-allowed; }
.progress-wrap { display: grid; grid-template-columns: 1fr auto; gap: 12px; align-items: center; }
.progress { height: 6px; overflow: hidden; border-radius: 99px; background: #ffffff37; }
.progress > span { display: block; height: 100%; width: 0; background: var(--gold); transition: width .2s ease; }
.counter { min-width: 58px; font-variant-numeric: tabular-nums; text-align: right; font-size: 13px; }
dialog { width: min(820px, calc(100% - 24px)); max-height: 85vh; padding: 22px; color: var(--ink); border: 0; border-radius: 16px; box-shadow: 0 20px 70px #0007; }
dialog::backdrop { background: #071325bb; }
.overview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
.overview-grid button { padding: 13px; text-align: left; border: 1px solid var(--line); border-radius: 9px; background: white; cursor: pointer; }
.overview-grid button:hover { border-color: var(--teal); background: #f1faf9; }
.overview-grid small { display: block; margin-bottom: 4px; color: var(--teal); font-weight: 800; }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }
@media (max-width: 760px) {
  .topbar { flex-wrap: wrap; }
  .topbar .brand { width: 100%; }
  .slide { min-height: 76vh; border-radius: 13px; }
  .graph { grid-template-columns: 1fr; }
  .arrow { transform: rotate(90deg); line-height: .75; }
  .controls { grid-template-columns: 1fr auto; }
  .progress-wrap { grid-column: 1 / -1; grid-row: 1; }
  .control-group:last-child { justify-self: end; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; transition-duration: .01ms !important; }
}
@media print {
  html, body, .app { display: block; background: white; }
  .topbar, .controls, dialog { display: none !important; }
  main { display: block; padding: 0; }
  .slide, .slide.active { display: flex !important; min-height: 95vh; margin: 0; border: 1px solid #ddd; border-radius: 0; box-shadow: none; break-after: page; }
  .slide.cover { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
}
"""

SCRIPT = r"""
(() => {
  const slides = [...document.querySelectorAll(".slide")];
  const counter = document.querySelector("#counter");
  const progress = document.querySelector("#progress");
  const status = document.querySelector("#slide-status");
  const dialog = document.querySelector("#overview");
  let index = 0;

  function show(nextIndex) {
    index = Math.max(0, Math.min(slides.length - 1, nextIndex));
    slides.forEach((slide, position) => {
      const active = position === index;
      slide.classList.toggle("active", active);
      slide.setAttribute("aria-hidden", String(!active));
    });
    counter.textContent = `${String(index + 1).padStart(2, "0")} / ${String(slides.length).padStart(2, "0")}`;
    progress.style.width = `${((index + 1) / slides.length) * 100}%`;
    progress.parentElement.setAttribute("aria-valuenow", String(index + 1));
    status.textContent = `Slide ${index + 1} of ${slides.length}: ${slides[index].dataset.title}`;
    document.querySelector("#previous").disabled = index === 0;
    document.querySelector("#next").disabled = index === slides.length - 1;
    history.replaceState(null, "", `#slide-${index + 1}`);
  }

  document.querySelector("#previous").addEventListener("click", () => show(index - 1));
  document.querySelector("#next").addEventListener("click", () => show(index + 1));
  document.querySelector("#overview-open").addEventListener("click", () => dialog.showModal());
  document.querySelector("#fullscreen").addEventListener("click", async () => {
    if (!document.fullscreenElement) await document.documentElement.requestFullscreen();
    else await document.exitFullscreen();
  });
  document.querySelector("#overview-close").addEventListener("click", () => dialog.close());
  document.querySelectorAll("[data-go]").forEach((button) => {
    button.addEventListener("click", () => {
      show(Number(button.dataset.go));
      dialog.close();
    });
  });

  document.addEventListener("keydown", (event) => {
    if (dialog.open || event.altKey || event.ctrlKey || event.metaKey) return;
    if (["ArrowRight", "PageDown", " "].includes(event.key)) {
      event.preventDefault();
      show(index + 1);
    } else if (["ArrowLeft", "PageUp"].includes(event.key)) {
      event.preventDefault();
      show(index - 1);
    } else if (event.key === "Home") {
      show(0);
    } else if (event.key === "End") {
      show(slides.length - 1);
    } else if (event.key.toLowerCase() === "o") {
      dialog.showModal();
    }
  });

  let touchStartX = null;
  document.querySelector("main").addEventListener("touchstart", (event) => {
    touchStartX = event.changedTouches[0].clientX;
  }, {passive: true});
  document.querySelector("main").addEventListener("touchend", (event) => {
    if (touchStartX === null) return;
    const delta = event.changedTouches[0].clientX - touchStartX;
    if (Math.abs(delta) > 70) show(index + (delta < 0 ? 1 : -1));
    touchStartX = null;
  }, {passive: true});

  const initial = Number(location.hash.match(/slide-(\d+)/)?.[1] || 1) - 1;
  show(initial);
})();
"""


def render_slide(index: int, slide: dict[str, object]) -> str:
    title = str(slide["title"])
    classes = "slide cover" if slide.get("cover") else "slide"
    points_markup = "\n".join(
        f"          <li>{escape(str(point))}</li>" for point in slide["points"]
    )
    points = (
        f'<ul class="points">\n{points_markup}\n        </ul>'
        if points_markup
        else ""
    )
    diagram = ""
    if slide.get("diagram"):
        diagram = """
        <div class="graph" role="img" aria-label="Graph flow: analyst routes to a specialist, then every path passes through compliance and returns a response.">
          <div class="node primary"><strong>Analyst</strong><small>classify + route</small></div>
          <div class="arrow" aria-hidden="true">→</div>
          <div class="node-column">
            <div class="node"><strong>Documents</strong><small>RAG sources</small></div>
            <div class="node"><strong>Rates / EMI</strong><small>exact tools</small></div>
            <div class="node"><strong>Review / decline</strong><small>bounded paths</small></div>
          </div>
          <div class="arrow" aria-hidden="true">→</div>
          <div class="node final"><strong>Compliance</strong><small>shared final checks</small></div>
          <div class="arrow" aria-hidden="true">→</div>
          <div class="node primary"><strong>Response</strong><small>back to UI</small></div>
        </div>
"""
    subtitle = (
        '<p class="subtitle">Intermediate Python · LangGraph, state, tools, retrieval, and tests</p>'
        if slide.get("cover")
        else ""
    )
    reflection = (
        f'<aside class="reflection"><strong>Talk it through:</strong> '
        f'{escape(str(slide["reflection"]))}</aside>'
        if slide.get("reflection") and not slide.get("cover")
        else ""
    )
    cover_disclaimer = (
        f'<p class="disclaimer">{escape(str(slide["reflection"]))}</p>'
        if slide.get("cover")
        else ""
    )
    source = (
        ""
        if slide.get("cover")
        else f'<p class="source">Explore in code: {escape(str(slide["source"]))}</p>'
    )
    cover_note = (
        ""
        if slide.get("cover")
        else f'<p class="eyebrow">Slide {index + 1:02d} · QuickLoan Agent Learning</p>'
    )
    return f"""
      <section class="{classes}" id="slide-{index + 1}" data-title="{escape(title, quote=True)}"
               aria-hidden="true" aria-labelledby="title-{index}">
        {cover_note}
        <h1 id="title-{index}">{escape(title)}</h1>
        {subtitle}
        {points}
        {diagram}
        {cover_disclaimer}
        {reflection}
        {source}
      </section>"""


def render_overview() -> str:
    buttons = "\n".join(
        f'<button type="button" data-go="{index}"><small>SLIDE {index + 1:02d}</small>'
        f'{escape(str(slide["title"]))}</button>'
        for index, slide in enumerate(SLIDES)
    )
    return buttons


def build_presentation() -> Path:
    slides_markup = "\n".join(
        render_slide(index, slide) for index, slide in enumerate(SLIDES)
    )
    document = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="An offline-capable, code-first presentation about the QuickLoan agent architecture.">
  <meta name="theme-color" content="#142844">
  <title>QuickLoan Agent Learning</title>
  <style>{STYLES}</style>
</head>
<body>
  <div class="app">
    <header class="topbar">
      <span class="brand">QUICKLOAN · AGENT LEARNING</span>
      <a href="README.md">Written lessons</a>
      <button id="overview-open" type="button" aria-haspopup="dialog">All slides <kbd>O</kbd></button>
      <button id="fullscreen" type="button">Fullscreen</button>
    </header>
    <main aria-label="Presentation slides">
{slides_markup}
    </main>
    <footer class="controls">
      <div class="control-group">
        <button class="control-button" id="previous" type="button" aria-label="Previous slide">← Previous</button>
      </div>
      <div class="progress-wrap">
        <div class="progress" role="progressbar" aria-label="Presentation progress" aria-valuemin="0" aria-valuemax="{len(SLIDES)}">
          <span id="progress"></span>
        </div>
        <span class="counter" id="counter"></span>
      </div>
      <div class="control-group">
        <span class="sr-only" id="slide-status" aria-live="polite"></span>
        <button class="control-button" id="next" type="button" aria-label="Next slide">Next →</button>
      </div>
    </footer>
  </div>
  <dialog id="overview" aria-labelledby="overview-title">
    <h2 id="overview-title">Choose a slide</h2>
    <div class="overview-grid">{render_overview()}</div>
    <p><button id="overview-close" type="button">Close</button></p>
  </dialog>
  <script>{SCRIPT}</script>
</body>
</html>
"""
    OUTPUT_PATH.write_text(document, encoding="utf-8")
    return OUTPUT_PATH


if __name__ == "__main__":
    print(f"Created {build_presentation()}")
