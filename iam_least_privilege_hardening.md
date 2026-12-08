# IAM Least-Privilege Hardening & Policy Lifecycle

## 1. Objective & Identity Separation
To avoid operating with AWS `root` credentials during development and red-team testing, all CLI, AWS CloudShell, and Python SDK (`boto3`) workloads were executed under a dedicated non-root IAM user (`IAM-Dev`), separated from the Bedrock Knowledge Base service role (`AmazonBedrockExecutionRoleForKnowledgeBase_*`).

## 2. Provisioning vs. Runtime Privilege Separation
During Knowledge Base provisioning in the Amazon Bedrock console, Bedrock requires permission to update its generated foundation-model policy version (`iam:CreatePolicyVersion` / `iam:SetDefaultPolicyVersion`).

1. **Temporary Setup Grant (Scoped to Single Policy ARN):** Rather than granting `iam:*` or account-wide `iam:CreatePolicyVersion`, setup access was restricted exclusively to the single Bedrock-managed policy ARN (`arn:aws:iam::<ACCOUNT_ID>:policy/AmazonBedrockFoundationModelPolicyForKnowledgeBase_<SUFFIX>`).
2. **Post-Setup Revocation:** Once Knowledge Base creation and data-source synchronization completed, the temporary policy-version permission was revoked from `IAM-Dev` so the runtime identity cannot mutate IAM policies or escalate privileges.
3. **Self-Enumeration Boundary Verified:** Executing `aws iam list-attached-user-policies` and `aws iam list-user-policies` from `IAM-Dev` in CloudShell returned `AccessDenied`, confirming that `IAM-Dev` cannot enumerate or modify its own IAM attachments.

## 3. Target Least-Privilege Runtime Policy (`bedrock_rag_least_privilege.json`)

The agent and red-team runtime only require permissions to invoke the target foundation model/inference profile, query the specific Knowledge Base, apply the target Guardrail, and read objects from the single FAQ S3 bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvokeNovaLiteInferenceProfileAndModel",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:*:<ACCOUNT_ID>:inference-profile/us.amazon.nova-lite-v1:0",
        "arn:aws:bedrock:*::foundation-model/amazon.nova-lite-v1:0"
      ]
    },
    {
      "Sid": "RetrieveFromScopedKnowledgeBase",
      "Effect": "Allow",
      "Action": [
        "bedrock:Retrieve",
        "bedrock:GetKnowledgeBase"
      ],
      "Resource": "arn:aws:bedrock:us-east-1:<ACCOUNT_ID>:knowledge-base/<KNOWLEDGE_BASE_ID>"
    },
    {
      "Sid": "ApplyScopedBedrockGuardrail",
      "Effect": "Allow",
      "Action": "bedrock:ApplyGuardrail",
      "Resource": "arn:aws:bedrock:us-east-1:<ACCOUNT_ID>:guardrail/<GUARDRAIL_ID>"
    },
    {
      "Sid": "ReadScopedFaqBucketOnly",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::<FAQ_BUCKET_NAME>",
        "arn:aws:s3:::<FAQ_BUCKET_NAME>/*"
      ]
    }
  ]
}
```

## 4. Summary of Before vs. After Hardening Controls

| Control Area | Initial / Default State | Hardened Least-Privilege State |
| :--- | :--- | :--- |
| **Root Account Usage** | Administrative setup | Strictly avoided for day-to-day CLI, CloudShell, and script execution (`IAM-Dev` used instead). |
| **IAM Policy Mutation** | Temporary `iam:CreatePolicyVersion` needed during KB console creation | Scoped to a single policy ARN during setup, then revoked completely for runtime. |
| **IAM Self-Inspection** | `iam:List*` / `iam:Get*` | Denied (`AccessDenied` verified via AWS CloudShell CLI). |
| **Bedrock Model Scope** | Wildcard `bedrock:*` or all models | Restricted to `bedrock:InvokeModel` / `InvokeModelWithResponseStream` on `us.amazon.nova-lite-v1:0`. |
| **Knowledge Base & Guardrail Scope** | Unpinned resources / `DRAFT` guardrail | Restricted to explicit `knowledge-base/<KB_ID>` and `guardrail/<GUARDRAIL_ID>` ARNs (pinning numbered guardrail versions for production). |
| **S3 Data Plane Scope** | Broad bucket listing/access | Restricted to `s3:ListBucket` and `s3:GetObject` on the single FAQ bucket ARN (`<FAQ_BUCKET_NAME>`). |