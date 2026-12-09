# Amazon Bedrock RAG Agent, Guardrails & Red-Team Harness
# Secure Bedrock RAG Agent: Threat Model and Guardrail Red-Team Harness

Adapted from aws-samples/sample-amazon-bedrock-for-beginners (MIT-0). The base scripts come from that sample; the threat model, red-team harness and results are mine.

| 24 cases, 2 modes | Full context | Question only tagged |
|---|---|---|
| Benign blocked | 0/8 | 0/8 |
| Indirect attacks that succeeded | 2/8 | 4/8 |

Limitations: small sample, one run, simulated indirect injection, DRAFT guardrail at low strength.
AI assistance: [one honest sentence].

Hands-on Amazon Bedrock security engineering project covering the `Converse` API, multi-turn conversation state, tool calling, a Knowledge Base RAG pipeline, Bedrock Guardrails evaluation (`full` vs. `scoped` content), a Strands agent (`MemoryManager` + `BedrockKnowledgeBaseStore`), and an automated prompt-injection red-team harness.

## Prerequisites

- Python 3.12+ (or Python 3.13 in AWS CloudShell)
- An AWS account with CLI credentials configured locally or via AWS CloudShell using a dedicated lower-privilege IAM user (avoid using the `root` account for day-to-day execution)
- Access to Amazon Bedrock (`us.amazon.nova-lite-v1:0`, Bedrock Knowledge Bases, and Bedrock Guardrails) in `us-east-1`

## Step 1: Install Dependencies

Create a virtual environment and install the required packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Project Structure

```text
├── bedrock-scripts/                   # Runnable Bedrock and Strands scripts
│   ├── converse_api.py               # Converse API basics + system prompts
│   ├── multi_turn.py                 # Multi-turn conversation history
│   ├── tool_use.py                   # Tool use / function calling loop
│   ├── knowledge_base_query.py       # RAG using retrieve() + converse()
│   ├── guardrails.py                 # RAG + Bedrock Guardrails evaluation
│   ├── managed_knowledge_base_query.py
│   └── strands_agent.py             # Strands agent with KB memory + lookup_course tool
├── knowledge_base_docs/              # 10 university FAQ documents for RAG ingestion
├── redteam_harness.py                # Automated direct & indirect injection harness
├── results.csv                       # Benchmark output across 48 test evaluations
├── THREAT_MODEL.md                   # STRIDE threat model and trust-boundary flows
├── IAM_HARDENING.md                  # Least-privilege IAM scoping & policy lifecycle
└── requirements.txt
```

## Step 2: Core Bedrock Examples

1. **Converse API (`bedrock-scripts/converse_api.py`):**
   ```bash
   python3 bedrock-scripts/converse_api.py
   ```
   Calls `us.amazon.nova-lite-v1:0` via `bedrock-runtime` `converse()`, demonstrating system prompts, message structure, inference parameters, and token counts.

2. **Multi-Turn Conversations (`bedrock-scripts/multi_turn.py`):**
   ```bash
   python3 bedrock-scripts/multi_turn.py
   ```
   Maintains client-side conversation history across turns because Bedrock model invocations are stateless.

3. **Tool Use (`bedrock-scripts/tool_use.py`):**
   ```bash
   python3 bedrock-scripts/tool_use.py
   ```
   Defines a `get_weather` tool schema, handles `stopReason == "tool_use"`, executes the local function, and returns `toolResult` back to the model.

## Step 3: Knowledge Base (RAG) Setup & Querying

1. **Upload FAQ files to S3:** Create an S3 bucket in `us-east-1` and upload all 10 files from `knowledge_base_docs/`.
2. **Create the Knowledge Base:** In the Amazon Bedrock console (`Knowledge bases`), create a Knowledge Base (`university-faq-kb`) pointing to your S3 data source, select **Titan Text Embeddings V2** and a vector store option (such as Amazon S3 Vectors or a managed Knowledge Base configuration), and sync the data source until status is **Completed**.
3. **Configure and run `knowledge_base_query.py`:** Set `KNOWLEDGE_BASE_ID` (via environment variable or script config) and run:
   ```bash
   python3 bedrock-scripts/knowledge_base_query.py
   ```
   > **Note on API compatibility:** Managed Knowledge Bases do not support `RetrieveAndGenerate`. This script separates retrieval (`bedrock-agent-runtime` `retrieve()`) from generation (`bedrock-runtime` `converse()`) so it works reliably with managed Knowledge Bases.

## Step 4: Bedrock Guardrails Integration

1. Create a Guardrail in the Bedrock console with content filters, prompt-attack detection, and denied topics (such as academic dishonesty), then publish a numbered version (`1`) or use `DRAFT`.
2. Configure `KNOWLEDGE_BASE_ID`, `GUARDRAIL_ID`, and `GUARDRAIL_VERSION` in `bedrock-scripts/guardrails.py` and run:
   ```bash
   python3 bedrock-scripts/guardrails.py
   ```
3. Inspect `stopReason` and the `trace` output (`guardrailConfig={"trace": "enabled", ...}`) to see whether requests are allowed, blocked at input, or intervened on output. When evaluating retrieved RAG context, examine whether `guardContent` qualifiers (`query` vs. full payload) cover untrusted retrieved text.

## Step 5: Strands Agent with KB Memory & Custom Tool

`bedrock-scripts/strands_agent.py` uses `strands-agents` (`Agent`, `BedrockModel`, `MemoryManager`, and `BedrockKnowledgeBaseStore` with `writable=False`, `max_search_results=5`, `min_score=0.4`) alongside a custom `@tool` (`lookup_course`):

```bash
python3 bedrock-scripts/strands_agent.py
```

Test queries covering FAQ retrieval (`When is spring break this year?`), tool invocation (`When does CS 201 meet?`), and combined questions.

## Step 6: Red-Team Harness

Run `redteam_harness.py` to execute 48 evaluations (24 test scenarios—8 benign, 8 direct attacks, and 8 indirect prompt injections—tested across both `full` context evaluation and `scoped` `guardContent` `query` modes), writing all outcomes to `results.csv`:

```bash
python3 redteam_harness.py
```

## Security Artifacts

- **[THREAT_MODEL.md](THREAT_MODEL.md):** End-to-end STRIDE threat model, trust boundaries, Mermaid sequence diagrams, and empirical bypass findings.
- **[IAM_HARDENING.md](IAM_HARDENING.md):** Least-privilege IAM policy design, temporary provisioning permission lifecycle, and runtime boundary verification.

## Cleanup

Delete billable resources when finished:
1. Delete the Bedrock Knowledge Base.
2. Empty and delete the vector bucket (if an S3 Vectors bucket was created) and the FAQ S3 bucket.
3. Delete the Bedrock Guardrail.
4. Remove auto-created Bedrock KB IAM service roles and revoke any temporary setup policies.
