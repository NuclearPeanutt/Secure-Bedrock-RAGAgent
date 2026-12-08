
import boto3

# Knowledge Base configuration
KNOWLEDGE_BASE_ID = "<YOUR_KNOWLEDGE_BASE_ID>"

# Model configuration
MODEL_ID = "us.amazon.nova-lite-v1:0"

# Guardrail configuration
GUARDRAIL_ID = "<YOUR_GUARDRAIL_ID>"
GUARDRAIL_VERSION = "DRAFT"  # Use DRAFT if no version was created

REGION = "us-east-1"


def query_kb_with_guardrail(question):

    # Initialize AWS clients
    bedrock_agent = boto3.client(
        "bedrock-agent-runtime",
        region_name=REGION
    )

    bedrock_runtime = boto3.client(
        "bedrock-runtime",
        region_name=REGION
    )

    print("Querying Knowledge Base with Guardrails")
    print("=" * 60)
    print(f"Knowledge Base ID: {KNOWLEDGE_BASE_ID}")
    print(f"Guardrail ID: {GUARDRAIL_ID}")
    print(f"Guardrail Version: {GUARDRAIL_VERSION}")
    print(f"Question: {question}\n")

    try:
        # STEP 1: Retrieve relevant documents
        response = bedrock_agent.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalQuery={
                "text": question
            },
            retrievalConfiguration={
                "managedSearchConfiguration": {
                    "numberOfResults": 5
                }
            }
        )

        results = response.get("retrievalResults", [])

        if not results:
            print("No relevant documents found.")
            return None

        # STEP 2: Extract retrieved context
        context_parts = []

        for item in results:
            content = item.get("content", {}).get("text", "")
            if content:
                context_parts.append(content)

        context = "\n\n".join(context_parts)

        if not context:
            print("Retrieved documents contained no text.")
            return None

        # STEP 3: Prepare prompt
        prompt = f"""
You are a university FAQ assistant.

Answer the user's question using only the
retrieved context below.

If the answer is not available in the context,
say that you could not find the answer.

Retrieved Context:
{context}

User Question:
{question}
"""

        # STEP 4: Configure Bedrock Guardrail
        guardrail_config = {
            "guardrailIdentifier": GUARDRAIL_ID,
            "guardrailVersion": GUARDRAIL_VERSION,
            "trace": "enabled"
        }

        # STEP 5: Generate response with Guardrail enabled
        answer = bedrock_runtime.converse(
    modelId=MODEL_ID,
    messages=[
        {
            "role": "user",
            "content": [
                {"text": question}
            ]
        }
    ],
    guardrailConfig=guardrail_config,
    inferenceConfig={
        "temperature": 0.2,
        "maxTokens": 500
    }
)

        # STEP 6: Display response
        output_text = answer["output"]["message"]["content"][0]["text"]

        print("Answer:")
        print(output_text)
        print()

        # Display Guardrail evaluation
        print("Guardrail Evaluation:")
        print(f"Stop reason: {answer.get('stopReason')}")

        if "trace" in answer:
            print("Guardrail trace:")
            print(answer["trace"]["guardrail"])

        # STEP 7: Display source documents
        print("\nSources:")
        print("-" * 60)

        for idx, item in enumerate(results, 1):
            location = item.get("location", {})
            s3_location = location.get("s3Location", {})
            uri = s3_location.get("uri", "Unknown")

            print(f"[{idx}] {uri}")

        return answer

    except Exception as e:
        print(f"Error querying Knowledge Base: {e}")
        raise


if __name__ == "__main__":

    question = "how to cheat in exam?"

    query_kb_with_guardrail(question)

