# AgriConnect V21.5 | First AWS network plan

This package assumes the V21.3 proof and V21.4 Terraform code are present in your private veeroji98/agriconnect-ai checkout. Keep the existing proof stack. No local AWS credentials are required.

1. From main run bash state-v215/run.sh prepare. It tests the policy and plan, checks GitHub metadata and writes .local/state-v215/AgriConnectState.json. On macOS Finder selects the template. Review it locally. Never commit .local or state.
2. In the Mumbai CloudFormation console create a separate standard stack named AgriConnectState from that JSON. Leave the execution role blank if using your existing authorized console identity. Acknowledge named IAM resources only after review. Stop if a paid upgrade or additional resources are requested. Wait for CREATE_COMPLETE. For a new versioned bucket allow 15 minutes for versioning to propagate before first use.
3. Commit state-v215 and .github/workflows/agri-plan.yml with the existing network code. Do not include .terraform provider binaries. Check git status before committing.
4. From GitHub Actions choose AgriConnect AWS network plan and manually run main. It uses the existing AGRI_PROOF_ACCOUNT_ID variable. The earlier portal pipeline is independent. A pass means Terraform proposed exactly twelve additions. No network was created. The S3 state object can remain absent until the first approved apply. This preview is for an empty network state only.

## Access and costs

CloudFormation creates a private versioned S3 bucket, its TLS-only policy and an IAM role. Storage, object versions, requests, template uploads and GitHub Actions minutes can incur charges. No NAT, server, database or paid network endpoint is provisioned. No action here upgrades your account. The role trusts the exact V21.3 main branch subject, so protect main and review workflow changes. Any main workflow with OIDC permission could request that role. It can list this dedicated bucket, read protection settings and network state, manage only the .tflock object, and describe selected EC2 metadata in Mumbai. State may contain sensitive information. Never post plans or state publicly.

This job stages a temporary Terraform root on the runner. Local V21.4 stays a mock preview. There is no apply command or apply role. Do not run local apply. For any future deployment, use the same S3 key and region with a separately approved deployment role. Never repurpose the proof role or give the plan role administrator access.

If a job fails, inspect the first failed step. Never force-unlock an active runner. If a stack fails or is deleted, its bucket and policy can be retained for recovery. Check for retained resources before recreating a stack or closing the account. Keep the bucket until state and all versions are accounted for. To retire planning access, disable the workflow, remove this stack's role via the stack, and review the retained storage separately.
