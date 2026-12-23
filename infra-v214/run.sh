#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export CHECKPOINT_DISABLE=1 AWS_EC2_METADATA_DISABLED=true TF_IN_AUTOMATION=true
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_PROFILE AWS_DEFAULT_PROFILE AWS_WEB_IDENTITY_TOKEN_FILE AWS_ROLE_ARN TF_CLI_ARGS TF_CLI_ARGS_test TF_CLI_ARGS_init TF_DATA_DIR TF_LOG
export AWS_CONFIG_FILE=/dev/null AWS_SHARED_CREDENTIALS_FILE=/dev/null
command -v terraform >/dev/null || { echo 'Install Terraform using brew tap hashicorp/tap && brew install hashicorp/tap/terraform'; exit 1; }
terraform version
terraform fmt -check -recursive
terraform -chdir=layout init -input=false -backend=false -no-color
terraform -chdir=layout validate -no-color
terraform -chdir=layout test -no-color
terraform init -input=false -backend=false -lockfile=readonly -no-color
terraform validate -no-color
terraform test -no-color
echo 'PASS V21.4 simulated network preview. No AWS resources created.'
