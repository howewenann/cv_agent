# CV Agent

A conversational companion to [Nicholas Howe’s](https://github.com/howewenann) CV, built with [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) and LangGraph.

A CV can tell you that I built an evaluation tool for retrieval-augmented generation (RAG). An interviewer will usually want to go further.

> How did you evaluate the answers?
>
> What could you measure without access to the retrieved passages?
>
> Where did automated scoring disagree with human reviewers?

I’m building CV Agent so visitors can follow questions like these from a CV entry into a project write-up. The aim is to explain the decisions behind the work, distinguish my contribution from the team’s, and say when the published material leaves a question unanswered.

**Status — in development.** The Python prototype includes a conversational agent, a request classifier and a streaming terminal client. Portfolio retrieval and the public website are still in development. The questions above illustrate the intended experience.

## How the hosted application will work

The portfolio will remain readable even when chat is unavailable. GitHub Pages will serve the CV and project pages independently. When a visitor asks a question, the browser will send it to a Python API on Vercel. The API will hold the provider credentials and stream the answer back to the page.

```mermaid
flowchart TD
    P["Portfolio on GitHub Pages"] -->|Visitor asks a question| A["FastAPI on Vercel"]
    A -->|Check request limits| G{"JeV guard middleware"}
    G -->|Out of scope| R["Return a scope reminder"]
    G -->|In scope| D["Deep Agents"]
    D <-->|Search and read| K["Approved Markdown documents"]
    D <-->|Generate| C["Cloudflare Workers AI"]
    D -.->|Fallback if quota permits| F["Groq"]
    D -->|Stream answer| A
```

The planned model setup uses **Clef-flash** for classification, **Gemma 4 26B** for generation and **GPT-OSS** through Groq as a fallback. The hosted integrations still need end-to-end testing. Visitors will only need a browser.

### Why use an agent for a CV?

The CV gives a concise account of roles and responsibilities. Project notes can explain a constraint, an alternative considered or a result that needs context. A question may call for either source or both.

For a question about RAG evaluation, the intended retrieval flow is to locate the relevant project note, read the section on evaluation methodology and check any claims about my role against the CV. If the note describes how answers were scored but gives no retrieval metrics, the assistant should make that gap explicit.

The first retrieval design uses file search and selective reads over a small collection of reviewed Markdown documents. This keeps the source material easy to inspect and update. Access will be restricted to documents approved for publication.

## What happens in the prototype

[agent.py](agent.py) assembles the agent with `create_deep_agent()`. The terminal client in [main.py](main.py) supplies a single thread ID for the life of the session. Each new question starts another invocation on that thread.

1. **Check scope.** [JeVGuardMiddleware](middleware/jev_guard.py) runs in `before_agent`. It sends the latest message and the [portfolio policy](prompts.py) to `TypeSafeClassifier`. The policy covers professional experience, projects, hiring questions and greetings.
2. **Decide whether to continue.** A score below `0.5` returns a predefined message and jumps to the end of the run. A score of `0.5` or higher allows the agent to continue. This threshold is provisional.
3. **Display one response.** The CLI reads model chunks from the `messages` stream. A rejection bypasses generation, so the CLI also listens for completed messages named `jev_guard` in `updates`. Filtering by name avoids printing a completed model answer twice.
4. **Retain the conversation.** LangGraph’s `InMemorySaver` keeps the thread available until the process exits.

Two limitations matter when interpreting a demo. The agent can see earlier turns, but the classifier currently sees only the latest message. A follow-up such as *“What did you try next?”* may therefore be rejected. Also, the only custom tool registered in [tools.py](tools.py) is an experimental multiplication tool. No portfolio documents are connected yet.

## Test the prototype locally

Local models are used for development and testing only. The CLI lets you exercise the middleware and streaming behaviour independently of the website.

### 1. Install the Python dependencies

From the repository root, using Python 3.12 with Conda:

```bash
conda create -n cv-agent python=3.12
conda activate cv-agent
python -m pip install -r requirements.txt
```

An existing Python 3.12 virtual environment also works. The dependency pins are in [requirements.txt](requirements.txt).

### 2. Check both model connections

[models.py](models.py) configures two independent clients. The checked-in addresses are development settings.

| Client | Test configuration | Required capability |
| --- | --- | --- |
| `ChatAnyLLM` | `google/gemma-4-12b` at `http://127.0.0.1:1234/v1` | OpenAI-compatible chat endpoint with streaming and tool calls |
| `TypeSafeClassifier` | `cloudflare_clef-flash` at `http://localhost:1234` | Compatible classification endpoint that returns the requested `Noul` score |

Loading Gemma in LM Studio covers the chat client only. Verify the classifier endpoint separately. Both clients point to port 1234 in the example, which does not establish that the server supports both APIs. If the classifier call fails, the turn can stop before any chat output appears.

Adjust the model IDs and endpoints to match your test services. The `xxxx` values are placeholders. The current code does not load credentials from `.env`. If a service requires a key, wire it to an environment variable before use and keep credentials out of version control.

### 3. Run a manual smoke test

```bash
python main.py
```

| Enter | What to check |
| --- | --- |
| “Hello, who are you?” | The assistant introduces its portfolio role and streams one answer. |
| “Write a recipe for pancakes.” | The guard should return the scope reminder without calling the chat model. |
| “What else?” after a portfolio question | Check whether the guard recognises an ambiguous follow-up. This is a known weak spot. |
| `exit` | The CLI exits. A new process starts a fresh conversation. |

These checks exercise routing and streaming. Factual accuracy will need a separate evaluation against the approved documents.

## Before public release

- [ ] Connect the reviewed CV and project notes through a read-only backend. Verify that unrelated files and unnecessary tools are inaccessible.
- [ ] Evaluate answers against supporting passages, including questions the documents cannot answer.
- [ ] Test the guard on follow-ups, topic changes and mixed requests. Handle classifier errors without forwarding unchecked input.
- [ ] Verify hosted tool calls, streaming and fallback behaviour with the same evaluation questions.
- [ ] Isolate visitor sessions and enforce request, model-call and token limits on the server.
- [ ] Deploy the API and portfolio. Test that the static CV stays accessible when chat is disabled.

**Operating goal — S$0 per month.** The planned service will stop accepting chat requests when its free allowance runs out. Billing controls and quota enforcement still need verification before launch.
