#!/bin/bash
set -euo pipefail
umask 077
[[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REF:-}" == refs/heads/main && "${ACCOUNT:-}" =~ ^[0-9]{12}$ ]] || { echo "Use the GitHub manual workflow on main"; exit 1; }
actual=$(aws sts get-caller-identity --query Arn --output text)
[[ "$actual" == "arn:aws:sts::${ACCOUNT}:assumed-role/AgriConnectNetworkCreate/AgriCreate-${GITHUB_RUN_ID}" ]] || { echo 'Unexpected identity'; exit 1; }
bucket="agri-tf-${ACCOUNT}-ap-south-1-v215"
export TF_IN_AUTOMATION=true CHECKPOINT_DISABLE=1 TF_VAR_target_account_id="$ACCOUNT"
s3check() {
  aws s3api "$1" --bucket "$bucket" --expected-bucket-owner "$ACCOUNT" --query "$2" --output text
}
[[ "$(s3check get-bucket-versioning Status)" == Enabled ]] || { echo 'Check S3 versioning'; exit 1; }
[[ "$(s3check get-bucket-encryption 'ServerSideEncryptionConfiguration.Rules[0].ApplyServerSideEncryptionByDefault.SSEAlgorithm')" == AES256 ]] || { echo 'Check encryption'; exit 1; }
for setting in BlockPublicAcls IgnorePublicAcls BlockPublicPolicy RestrictPublicBuckets; do
  [[ "$(s3check get-public-access-block "PublicAccessBlockConfiguration.$setting")" == True ]] || { echo "Check $setting"; exit 1; }
done
echo "PASS role, bucket versioning, encryption and blocked public access"
existing=$(aws ec2 describe-vpcs --region ap-south-1 --filters Name=cidr-block,Values=10.42.0.0/16 --query 'length(Vpcs)' --output text)
[[ "$existing" == 0 ]] || { echo "STOP existing 10.42.0.0/16 VPC. Inspect state before retrying."; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/layout"
cp infra-v214/{network.tf,versions.tf,.terraform.lock.hcl} "$tmp/"
cp infra-v214/layout/main.tf "$tmp/layout/"
cd "$tmp"
cat >backend.tf <<BACKEND
terraform {
  backend "s3" {
    bucket = "$bucket"
    key = "network/demo/terraform.tfstate"
    region = "ap-south-1"
    encrypt = true
    use_lockfile = true
    allowed_account_ids = ["$ACCOUNT"]
  }
}
BACKEND
terraform init -input=false -lockfile=readonly -no-color
terraform validate -no-color
terraform plan -no-color -input=false -lock-timeout=45s -out=network.plan
expected=$(terraform show -json network.plan | python3 -I -B "$GITHUB_WORKSPACE/deploy-v216/gate.py")
[[ "$expected" =~ ^CREATE-[0-9a-f]{40}-[0-9a-f]{64}$ ]] || exit 1
if [[ "$APPROVAL" == PREVIEW ]]; then
  echo "Preview only. Review the 12 additions above. Approval token for this commit and plan:" | tee -a "$GITHUB_STEP_SUMMARY"
  echo "$expected" | tee -a "$GITHUB_STEP_SUMMARY"
  exit 0
fi
[[ "$APPROVAL" == "$expected" && "$GITHUB_RUN_ATTEMPT" == 1 ]] || { echo 'STOP incorrect or stale approval. Run a new preview.'; exit 1; }
[[ "$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)" == "$GITHUB_SHA" ]] || { echo 'STOP main has changed'; exit 1; }
terraform apply -input=false -lock-timeout=45s -no-color network.plan
terraform plan -input=false -lock-timeout=45s -no-color -detailed-exitcode
echo "PASS V21.6 network created. Follow-up plan returned no changes." | tee -a "$GITHUB_STEP_SUMMARY"
