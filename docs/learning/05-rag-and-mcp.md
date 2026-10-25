# Part 05: Retrieval-Augmented Generation and MCP

## RAG in one sentence

Retrieval-Augmented Generation (RAG) finds relevant source text first, then
asks a language model to answer using that text. The intended benefit is
grounding an answer in project documents rather than relying only on the
model's training.

## QuickLoan's document path

1. `data/ingest.py` reads Markdown files from `data/documents/`.
2. A recursive splitter creates chunks of about 800 characters with 120
   characters of overlap.
3. Chroma stores the chunks and their source filenames using a local ONNX
   MiniLM embedding function.
4. `quickloan/retrieval.py` searches the collection and discards chunks whose
   distance is above the configured threshold.
5. `documents_agent` sends retrieved excerpts to the model, asks it not to
   exceed those sources, and adds source filenames to the answer.

```mermaid
flowchart LR
    Markdown[Policy and product Markdown] --> Split[Chunk with overlap]
    Split --> Embed[Local ONNX embeddings]
    Embed --> Index[(Chroma collection)]
    Question[User question] --> Search[Similarity search]
    Index --> Search
    Search --> Filter[Distance cutoff]
    Filter --> Prompt[Prompt with source excerpts]
    Prompt --> Answer[Grounded answer and source names]
```

RAG is not a truth guarantee. Retrieval can miss the right passage, select a
weak match, or return outdated text. The cutoff and "no relevant document"
response reduce the temptation to answer from poor evidence; they need to be
evaluated against real examples before any real use.

## Why keep rates out of RAG documents?

Rates are structured, changeable values. QuickLoan keeps them in SQLite so
the rate tool can return a specific slab and effective date. Documents explain
policy and process. Keeping those responsibilities separate avoids a stale
paragraph in a guide silently becoming a second source of truth for rates.

## MCP in one sentence

The Model Context Protocol (MCP) defines a standard way for an application
to discover and call tools exposed by a server. QuickLoan's
[mcp_server.py](../../mcp_server.py) exposes the same SQLite and EMI functions
over STDIO. `quickloan/mcp_client.py` launches that server and discovers the
requested tool.

MCP does not make a tool more correct or secure by itself. The server still
needs validation and the same careful data boundaries as direct Python calls.

## Compare the two boundaries

| Concern | RAG | MCP |
|---|---|---|
| Main job | Find relevant document passages | Call a named capability |
| QuickLoan example | Product and policy Markdown | Rate, eligibility, and EMI functions |
| Output | Text chunks with source metadata | Structured tool result |
| Main risk to test | Irrelevant or missing evidence | Invalid inputs or tool/server failures |

## Practice

Run `python -m data.ingest` only when you intend to replace the local
collection. The script deletes and rebuilds that named collection. To learn
without changing the project index, inspect the splitter and retrieval code
first.

Find where the response includes the retrieved source names in
[quickloan/agents/documents.py](../../quickloan/agents/documents.py).

## Go deeper

- [Chroma documentation](https://docs.trychroma.com/docs/overview/introduction)
- [Model Context Protocol introduction](https://modelcontextprotocol.io/introduction)
- [LangChain retrieval concepts](https://docs.langchain.com/oss/python/langchain/retrieval)

## Interactive architecture sorter

Sort each item into **RAG**, **MCP/tool**, or **neither**:

| Item | Your answer |
|---|---|
| Find the paragraph about required home-loan documents | ______ |
| Look up the rate slab for a given CIBIL score | ______ |
| Calculate monthly payment from principal, rate, and tenure | ______ |
| Save the conversation thread | ______ |

<details>
<summary>Reveal the sorting key</summary>

- Required-documents paragraph: **RAG**.
- Rate slab: **MCP/tool** (or local tool path).
- EMI calculation: **MCP/tool** (or local tool path).
- Conversation thread persistence: **neither**; it is the checkpointer.

</details>

## Retrieval-tuning game

Imagine a relevant policy statement sits across a chunk boundary. What does
`chunk_overlap` try to improve? What trade-off does overlap create?

<details>
<summary>Reveal the trade-off</summary>

Overlap keeps some neighboring text in both chunks, making it less likely
that splitting separates a key statement from its context. The cost is more
chunks, storage, and possibly redundant retrieved passages. The current 800
character chunk size and 120 character overlap are demo settings, not
universally optimal values.

</details>

## RAG evidence courtroom

One learner plays the **retriever** and reads the selected passage. Another
plays the **answerer** and may only state what that passage supports. A third
plays the **reviewer** and asks:

1. Does the passage answer the question?
2. Is its source filename retained?
3. Should the system answer if retrieval returns no usable passage?

<details>
<summary>Debrief</summary>

The answerer should not fill gaps with model memory. QuickLoan's intended
fallback is to say it could not verify the information and direct the user to
the fictional institution. RAG grounds an answer; it does not prove that the
source itself is current or correct.

</details>
