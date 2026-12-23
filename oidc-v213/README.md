# AgriConnect V21.3

Use this kit from ~/Developer/agriconnect-ai on main with Python 3.9+ and authenticated GitHub CLI. No AWS CLI login, access key, or personal token input is needed. Keep using the existing V20 pipeline.

1. Run bash oidc-v213/run.sh prepare. It reads GitHub metadata for the private repository, creates a manual workflow and generates .local/oidc-v213/AgriConnectProof.json. Finder selects it on macOS. Review the template. The exact subject assumes the default immutable GitHub OIDC format for new repos. Custom subjects require a matching policy. Never loosen the branch or add wildcards.
2. In AWS IAM, check Identity providers for token.actions.githubusercontent.com. If it exists, verify its audience includes sts.amazonaws.com and use Reuse below. Otherwise use Create. Do not delete a shared provider.
3. In CloudFormation in Mumbai, create a standard stack using the uploaded JSON. Use AgriConnectProof as the stack name and select the provider mode above. Leave other options at defaults, review and acknowledge named IAM resources, then submit. Wait for CREATE_COMPLETE. CloudFormation stores the uploaded template in S3. Check costs in Billing. If service access is restricted on your plan, stop before upgrading.
4. Commit only oidc-v213 and .github/workflows/aws-identity.yml. Check git status first for unrelated staged changes. Push main, then run bash oidc-v213/run.sh verify. Copy ProofRoleArn from the stack Outputs into the hidden terminal prompt. This sets or replaces AGRI_PROOF_ACCOUNT_ID in GitHub repository variables with the numeric ID, then starts a manual Actions run and watches it. The value is metadata visible to repository collaborators. Keep secrets out of chat and Git.
5. The proof job checks the exact assumed-role session. It requires no checkout. Any workflow on this repo's main branch with id-token permission can request this role. The inline deny prevents resource access. Do not use this role for deploying infrastructure. Create separate restricted roles later. The original portal workflow still runs on a main push.

Troubleshooting
- For missing workflow, confirm the commit reached main and Actions is enabled. If the push fails due to workflow scope, run gh auth refresh -h github.com -s workflow and retry git push origin main.
- For a failed stack inspect the first failed resource under Events. Check provider mode if the provider already exists. Do not share account IDs, signed URLs or tokens.
- For a failed run inspect the AWS identity job in Actions. Verify the repository's default ID-based subject, main branch, correct AWS account and provider audience. Rerun verify after correcting the issue.
- To retire this test, disable the AWS identity workflow, remove the repository variable and delete the stack only after checking that no other roles rely on its provider. A reused provider is external to this stack. The uploaded template may remain in S3. Keep any shared bucket.
