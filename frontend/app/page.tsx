import Link from "next/link";
import { ArrowRight } from "@/components/Icons";
import SystemSnapshot from "@/components/SystemSnapshot";

const INGESTION = [
  {
    step: "Route",
    body: "Each PDF, DOCX or image is routed by its content type. Scanned pages are detected so they skip the empty text layer.",
  },
  {
    step: "Extract",
    body: "Text layers are read directly. Pages with tables, charts or large figures go to a vision model that writes tables as markdown and describes charts. Tesseract OCR reads scanned pages and covers vision failures.",
  },
  {
    step: "Chunk",
    body: "Passages split at headings and paragraph breaks, around 500 tokens each. Tables are never split, and every passage keeps its document, page and section.",
  },
  {
    step: "Index",
    body: "Every passage goes into a Chroma vector store, embedded by a locally fine-tuned model, and into a BM25 keyword index.",
  },
];

const QUERY = [
  {
    step: "Understand",
    body: "Input guardrails and a greeting check run first. Follow-ups are rewritten into standalone questions from the last few turns, and a semantic cache answers repeats instantly.",
  },
  {
    step: "Retrieve",
    body: "Compound questions are split, each is expanded into several phrasings, and dense and keyword search run in parallel. Weighted Reciprocal Rank Fusion merges the lists.",
  },
  {
    step: "Check",
    body: "A sufficiency gate decides whether the passages can answer. If not, a web search fills the gap, and a cross-encoder reranks the best 20 candidates down to 8.",
  },
  {
    step: "Answer",
    body: "Gemini writes an answer with an inline citation on every claim. Each claim is then checked against its source, and unsupported ones are removed before you see it.",
  },
];

const RESULTS = [
  { value: "0.84", label: "Faithfulness", note: "claims supported by the retrieved passages" },
  { value: "0.90", label: "Context recall", note: "needed facts present in what was retrieved" },
  { value: "0.73", label: "Answer relevancy", note: "answers that address the question" },
  { value: "0.63", label: "Context precision", note: "relevant passages ranked near the top" },
];

const ADAPTATION = [
  {
    title: "Local embedding model",
    body: "bge-base-en-v1.5 fine-tuned on 8,273 AMU question-passage pairs replaced the hosted Gemini embeddings. End-to-end scores stayed within 0.025 while each question got about 8 seconds faster.",
  },
  {
    title: "Distilled query model",
    body: "Six small query tasks (greeting, guardrail, follow-up rewrite, expansion, decomposition, web query rewrite) were distilled from Qwen3-14B into a LoRA-tuned Qwen3-1.7B served on CPU. Decomposition accuracy rose from 69.5% to 98.9%.",
  },
];

const FACTS = [
  { term: "Corpus", detail: "146 AMU documents, 2,893 pages, 4,727 passages" },
  { term: "Formats", detail: "PDF, DOCX, JPG, PNG" },
  { term: "Retrieval", detail: "bge-base-amu + BM25, weighted RRF" },
  { term: "Reranking", detail: "ms-marco-MiniLM cross-encoder, 20 to 8" },
  { term: "Generation", detail: "Gemini Flash-Lite, per-claim verification" },
  { term: "Query tasks", detail: "Qwen3-1.7B + LoRA, llama.cpp on EC2" },
  { term: "Web fallback", detail: "Tavily, with a relevance filter" },
  { term: "Evaluation", detail: "RAGAS, judged by gpt-oss-120b" },
  { term: "Stack", detail: "FastAPI, LangChain, Chroma, Next.js" },
];

function Steps({ items }: { items: { step: string; body: string }[] }) {
  return (
    <ol className="mt-4 grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
      {items.map((stage, index) => (
        <li key={stage.step} className="bg-raised p-5">
          <h3 className="flex items-center gap-2.5 text-sm font-semibold">
            <span className="tnum flex size-5 items-center justify-center rounded bg-accent-soft font-mono text-[11px] text-accent-strong">
              {index + 1}
            </span>
            {stage.step}
          </h3>
          <p className="mt-2.5 text-[13px] leading-relaxed text-ink-2">{stage.body}</p>
        </li>
      ))}
    </ol>
  );
}

export default function Home() {
  return (
    <main className="h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-4 pb-20 pt-12 sm:px-6 sm:pt-16">
        <div className="grid gap-x-12 gap-y-10 lg:grid-cols-[1fr_22rem] lg:items-start">
          <div>
            <p className="text-xs font-medium text-accent-strong">
              Multimodal Hybrid-Retrieval RAG Framework · B.Tech project, ZHCET, AMU
            </p>
            <h1 className="mt-3 max-w-[22ch] text-balance text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
              Answers about Aligarh Muslim University, cited to the official page
            </h1>
            <p className="mt-5 max-w-[62ch] text-[15px] leading-relaxed text-ink-2">
              A question-answering system over AMU&apos;s official documents: the Act, Statutes and
              Ordinances, admission guides, fee schedules, examination, hostel, leave and service
              rules. It reads tables, charts and scanned pages, searches by meaning and by exact
              terms, understands follow-up questions, and cites the document page or web page
              behind every claim.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                href="/chat"
                className="inline-flex items-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-accent-strong"
              >
                Open the chat
                <ArrowRight width="15" height="15" />
              </Link>
              <Link
                href="/evaluation"
                className="inline-flex items-center gap-2 rounded-md border border-line-strong bg-raised px-4 py-2 text-sm font-medium text-ink transition-colors hover:bg-sunken"
              >
                View evaluation results
              </Link>
            </div>
          </div>

          <SystemSnapshot />
        </div>

        <section className="mt-16">
          <h2 className="text-lg font-semibold tracking-tight">How a document is ingested</h2>
          <Steps items={INGESTION} />
        </section>

        <section className="mt-10">
          <h2 className="text-lg font-semibold tracking-tight">How a question is answered</h2>
          <Steps items={QUERY} />
        </section>

        <section className="mt-14">
          <h2 className="text-lg font-semibold tracking-tight">Results</h2>
          <p className="mt-2 max-w-[70ch] text-sm leading-relaxed text-ink-2">
            Scored with RAGAS on 66 hand-written questions over the AMU corpus, judged by a model
            from a different family than the generator. Table and chart questions scored highest
            (faithfulness 0.92, recall 1.00); most failures came from retrieving the wrong section
            or the wrong edition of a document.
          </p>
          <dl className="mt-4 grid gap-px overflow-hidden rounded-lg border border-line bg-line grid-cols-2 lg:grid-cols-4">
            {RESULTS.map((metric) => (
              <div key={metric.label} className="bg-raised p-5">
                <dt className="text-xs text-muted">{metric.label}</dt>
                <dd className="tnum mt-1 text-2xl font-semibold tracking-tight">{metric.value}</dd>
                <dd className="mt-1 text-[12px] leading-snug text-ink-2">{metric.note}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="mt-14">
          <h2 className="text-lg font-semibold tracking-tight">Less dependence on hosted APIs</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            {ADAPTATION.map((item) => (
              <div key={item.title} className="rounded-lg border border-line bg-raised p-5">
                <h3 className="text-sm font-semibold">{item.title}</h3>
                <p className="mt-2 text-[13px] leading-relaxed text-ink-2">{item.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mt-14 grid gap-x-12 gap-y-6 lg:grid-cols-[1fr_1fr]">
          <div>
            <h2 className="text-lg font-semibold tracking-tight">What to try</h2>
            <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-ink-2">
              <li>
                <span className="font-medium text-ink">Ask an AMU question.</span> Pick an example on
                the chat page, such as the fee refund rules or Ph.D. duration, then click a citation
                number to open the page with the passage highlighted.
              </li>
              <li>
                <span className="font-medium text-ink">Ask a follow-up.</span> Questions like
                &ldquo;what about for teachers?&rdquo; are resolved against the conversation.
              </li>
              <li>
                <span className="font-medium text-ink">Ask something the documents do not cover.</span>{" "}
                The system falls back to the web, or offers a &ldquo;Do web search&rdquo; button when the
                documents could not answer.
              </li>
              <li>
                <span className="font-medium text-ink">Upload your own file.</span> Send it to this
                chat to keep it private and out of the shared corpus.
              </li>
              <li>
                <span className="font-medium text-ink">Compare evaluation runs.</span> The evaluation
                page shows RAGAS scores per configuration and per question.
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-lg font-semibold tracking-tight">Specification</h2>
            <dl className="mt-3 overflow-hidden rounded-lg border border-line bg-raised">
              {FACTS.map((fact) => (
                <div key={fact.term} className="grid grid-cols-[7.5rem_1fr] gap-3 border-b border-line px-4 py-2.5 text-sm last:border-b-0">
                  <dt className="text-muted">{fact.term}</dt>
                  <dd className="text-ink">{fact.detail}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <p className="mt-16 border-t border-line pt-5 text-xs leading-relaxed text-muted">
          Keshav Varshney and Aryan Verma, under the guidance of Mr. Misbahul Haque, Interdisciplinary
          Centre for Artificial Intelligence, ZHCET, Aligarh Muslim University.
        </p>
      </div>
    </main>
  );
}
