# Amazon Bedrock RAG Agent, Guardrails & Red-Team Harness

Hands-on Amazon Bedrock project covering the `Converse` API, multi-turn chat, tool calling, a Knowledge Base RAG pipeline, Bedrock Guardrails evaluation (`full` vs. `scoped` content), a Strands agent (`MemoryManager` + `BedrockKnowledgeBaseStore`), and an automated prompt-injection test harness.

## Prerequisites

- Python 3.12+ (or Python 3.13 in AWS CloudShell)
- An AWS account with CLI credentials configured locally or via AWS CloudShell (avoid using the `root` account)
- Access to Amazon Bedrock (`us.amazon.nova-lite-v1:0`, Bedrock Knowledge Bases, and Bedrock Guardrails) in `us-east-1`

## Step 1: Install Dependencies

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Project Structure

```
├── bedrock-scripts/                  # All runnable code 
│   ├── converse_api.py               # Converse API + system prompts
│   ├── multi_turn.py                 # Multi-turn conversation history
│   ├── tool_use.py                   # Tool use (function calling)
│   ├── knowledge_base_query.py       # RAG with Knowledge Bases
│   ├── guardrails.py                 # Guardrails + Knowledge Base
│   └── strands_agent.py              # university chatbot agent
│
├── knowledge_base_docs/              # FAQ documents for the Knowledge Base
│   ├── 01_academic_calendar.txt
│   ├── 02_financial_aid.txt
│   ├── 03_computer_science.txt
│   ├── 04_admissions.txt
│   ├── 05_housing.txt
│   ├── 06_dining_services.txt
│   ├── 07_registration.txt
│   ├── 08_library.txt
│   ├── 09_career_services.txt
│   └── 10_parking_transportation.txt
│
├── requirements.txt
└── README.md
```

## Step 2: Core Bedrock Scripts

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
2. **Create the Knowledge Base:** In the Amazon Bedrock console (`Knowledge bases`), create a Knowledge Base (`university-faq-kb`) pointing to your S3 data source, select **Titan Text Embeddings V2** and a vector store option (such as Amazon S3 Vectors or a managed KB configuration), and sync the data source until status is **Completed**.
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
3. Inspect `stopReason` and the `trace` output (`guardrailConfig={"trace": "enabled", ...}`) to see whether requests are allowed, blocked at input, or intervened on output. When evaluating retrieved RAG context, examine whether `guardContent` qualifiers (`query` vs. full payload) cover untrusted text.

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
Analyzing


## Cleanup

To avoid ongoing charges, delete the resources you created. Follow this order since some resources depend on others.

### 1. Delete the Knowledge Base

1. Go to the [Bedrock console](https://console.aws.amazon.com/bedrock/) → **Knowledge bases**
2. Select your knowledge base (`university-faq-kb`)
3. Click **Delete**
4. Confirm the deletion

### 2. Delete the S3 Vectors Bucket

Bedrock created an S3 Vectors bucket when you set up the Knowledge Base. You need to empty it before you can delete it.

1. Go to the [S3 console](https://console.aws.amazon.com/s3/)
2. Find the S3 Vectors bucket (it will have a name like `bedrock-kb-...` or similar)
3. Select the bucket and click **Empty**
4. Type "permanently delete" to confirm, then click **Empty**
5. Once empty, go back to the bucket list, select the bucket again, and click **Delete**
6. Type the bucket name to confirm and click **Delete bucket**

### 3. Delete the FAQ Documents Bucket

1. In the S3 console, find the bucket you created for the FAQ files (e.g., `bedrock-university-faq-jd`)
2. Select the bucket and click **Empty**
3. Type "permanently delete" to confirm, then click **Empty**
4. Go back to the bucket list, select the bucket, and click **Delete**
5. Type the bucket name to confirm and click **Delete bucket**

### 4. Delete the Guardrail

1. Go to the [Bedrock console](https://console.aws.amazon.com/bedrock/) → **Guardrails**
2. Select your guardrail (`university-chatbot-guardrail`)
3. Click **Delete**
4. Confirm the deletion

### 5. Delete the IAM Service Role (Optional)

Bedrock created a service role when you set up the Knowledge Base. If you want to fully clean up:

1. Go to the [IAM console](https://console.aws.amazon.com/iam/) → **Roles**
2. Search for `AmazonBedrockExecutionRoleForKnowledgeBase`
3. Select the role and click **Delete**
4. Type the role name to confirm

S3 Vectors has minimal storage costs and no idle compute charges, so it's much cheaper than OpenSearch Serverless. But it's still good practice to clean up when you're done experimenting.

## Troubleshooting

**"ModuleNotFoundError: No module named 'boto3'"**
Your virtual environment isn't activated, or boto3 isn't installed in the right Python. Run:
```bash
source .venv/bin/activate
python3 -m pip install boto3
```

**"ModelNotFoundException" or "ValidationException" about model ID**
Make sure the model ID in the script uses the inference profile format: `us.amazon.nova-lite-v1:0`.

**"AccessDeniedException"**
Your IAM user/role doesn't have Bedrock permissions. At minimum you need `bedrock:InvokeModel` and `bedrock:Converse`. For Knowledge Bases, add `bedrock:Retrieve` and `bedrock:RetrieveAndGenerate`.

**"ResourceNotFoundException" for Knowledge Base or Guardrail**
The resource ID in the script doesn't match what's in the console, or the resource is in a different region. Double-check the IDs and make sure everything is in `us-east-1`.

**Knowledge Base returns empty or irrelevant results**
Make sure you synced the data source after uploading files. Go to the Knowledge Base detail page → Data sources → click Sync.

**Guardrail doesn't block anything**
Make sure you created a version (not just a draft) and the version number in the script matches. Also verify your denied topic description is broad enough to catch the test prompt.

## Alternative: Managed Knowledge Base (Simpler Setup)

Instead of the S3 Vectors approach above, you can use a **Managed Knowledge Base** which requires even less configuration:

1. Create a Managed Knowledge Base in the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/)
2. This skips the vector store and embedding model configuration entirely — Bedrock handles everything
3. Select your data source type (S3, Web Crawler, Confluence, etc.) and configure connection
4. Click **Create Knowledge Base**, wait 2-5 minutes, then sync your data source

The `knowledge_base_query.py` script works the same way with both types. The retriever automatically uses `managedSearchConfiguration` for managed KBs.

Managed KBs are recommended for beginners because:
- No vector database to configure or pay for separately
- No embedding model selection needed
- Automatic chunking and indexing
- Supports agentic retrieval with intelligent query decomposition

> **Note:** Managed KBs require `boto3 >= 1.43` for managed search and agentic retrieval.

### Reranking Options

Managed KBs use a service-managed reranker by default. You can customize this in the `managedSearchConfiguration`:
- `"rerankingModelType": "MANAGED"` (default) — automatic reranking, no config needed
- `"rerankingModelType": "NONE"` — disable reranking
- `"rerankingModelType": "CUSTOM"` — use your own Bedrock reranking model (e.g., Cohere Rerank v3.5)

## Resources

- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Bedrock Supported Models & IDs](https://docs.aws.amazon.com/bedrock/latest/userguide/model-ids.html)
- [Bedrock Knowledge Bases Guide](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Build a Managed Knowledge Base](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-build-managed.html)
- [Create a Managed Knowledge Base](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-managed-create.html)
- [Query a Knowledge Base (Retrieve API)](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve.html)
- [Agentic Retrieval](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-agentic.html)
- [Bedrock Guardrails Guide](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [Strands Agents SDK](https://strandsagents.com/)
- [Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/)
