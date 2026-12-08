
import boto3

# Your Knowledge Base ID
KNOWLEDGE_BASE_ID = "<YOUR_KNOWLEDGE_BASE_ID>"

# Amazon Nova Lite inference profile
MODEL_ID = "us.amazon.nova-lite-v1:0"

REGION = "us-east-1"


def query_knowledge_base(question):

    # Initialize AWS clients
    bedrock_agent_runtime = boto3.client(
        "bedrock-agent-runtime",
        region_name=REGION
    )

    bedrock_runtime = boto3.client(
        "bedrock-runtime",
        region_name=REGION
    )

    print("Querying Bedrock Knowledge Base")
    print("=" * 60)
    print(f"Knowledge Base ID: {KNOWLEDGE_BASE_ID}")
    print(f"Question: {question}\n")

    try:
        # STEP 1: Retrieve relevant documents
        response = bedrock_agent_runtime.retrieve(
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

        # STEP 2: Extract retrieved context
        results = response.get("retrievalResults", [])

        if not results:
            print("No relevant documents found.")
            return None

        context_parts = []

        for item in results:
            content = item.get("content", {}).get("text", "")
            if content:
                context_parts.append(content)

        context = "\n\n".join(context_parts)

        if not context:
            print("Retrieved documents contained no text.")
            return None

        # STEP 3: Generate answer using Amazon Nova Lite
        prompt = f"""
You are a university FAQ assistant.

Answer the user's question using ONLY the
information provided in the retrieved context.

If the answer is not available in the context,
clearly state that you could not find the answer.

Retrieved Context:
{context}

User Question:
{question}
"""

        answer = bedrock_runtime.converse(
            modelId=MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"text": prompt}
                    ]
                }
            ],
            inferenceConfig={
                "temperature": 0.2,
                "maxTokens": 500
            }
        )

        # STEP 4: Display generated answer
        output_text = answer["output"]["message"]["content"][0]["text"]

        print("Answer:")
        print(output_text)
        print()

        # STEP 5: Display source documents
        print("Sources:")
        print("-" * 60)

        for idx, item in enumerate(results, 1):
            location = item.get("location", {})
            s3_location = location.get("s3Location", {})
            uri = s3_location.get("uri", "Source location unavailable")

            print(f"[{idx}] {uri}")

        return answer

    except Exception as e:
        print(f"Error querying Knowledge Base: {e}")
        print("\nCheck the following:")
        print("1. Knowledge Base ID is correct.")
        print("2. S3 data source has been synchronized.")
        print("3. IAM permissions include bedrock:Retrieve.")
        print("4. IAM permissions include bedrock:InvokeModel.")
        print("5. Nova Lite is accessible in the selected region.")
        raise


if __name__ == "__main__":

    question = "When is spring break this year?"

    query_knowledge_base(question)

