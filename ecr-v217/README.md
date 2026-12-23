# V21.7 | AgriConnect private images

From ~/Developer/agriconnect-ai run bash ecr-v217/run.sh prepare. It uses gh to read repository metadata and generates .local/ecr-v217/AgriConnectRegistry.json for the private main branch owner. Review that template locally. No AWS calls are made during preparation.

Commit only ecr-v217 and the two agri-images YAML files. The main push builds eight Linux AMD64 images on a GitHub-hosted runner. The automatic job has no OIDC permission. Build checks verify non-root runtime user, architecture and selected files/imports. The backend build also runs the V12.3 circuit breaker, retry and bulkhead tests. Existing lab services can stay running. The optional local build requires Docker Desktop with Buildx and AMD64 emulation on Apple Silicon. It replaces only local agriconnect/<service>:candidate tags.

## After a green build

Use CloudFormation in Mumbai to create a separate AgriConnectRegistry stack from the generated template. Check the stack creates eight private repositories and a publisher role only. Review the named IAM capability. Do not upgrade your AWS plan automatically. Keep V21.3 and V21.5. The V21.6 creator role is unnecessary here.

The GitHub role is restricted to the owner actor ID, repository main subject and reusable publisher job. Protect main. The role has registry authentication in Mumbai and upload/scan permissions limited to the eight repositories. It has no image delete permissions. Repositories use AES256 and immutable full-commit tags. Untagged images become eligible for expiry after seven days. Tagged releases are retained and incur storage costs. Deleting the stack retains repositories. Registry-level settings may affect basic scan behavior. Review AWS billing and ECR scanning mode beforehand.

From a clean main checkout after reviewing the build and CREATE_COMPLETE, manually request publication with

    gh workflow run agri-images.yml --ref main -f "publish=PUBLISH-$(git rev-parse HEAD)"

Review the GitHub Actions summary. Publication rebuilds the same commit. Base image tags and package downloads may change between builds. Use the registry digests for deployment. If a run was interrupted, existing immutable tags are reused and checked again. Fixes require a new commit. Scan errors or reported critical findings fail the workflow after upload. Review high findings too. Basic scans do not assure application dependency security. No services are started in AWS.

## Scope

This package includes the API, inventory, orders, gateway, payment simulator, relay, consumer and analytics/forecasting worker. It reconstructs the Docker lab sources with V12.3 payment controls and a small API landing page. It does not import your local modifications. The V19 portal, Keycloak, PostgreSQL, Kafka and Redis are separate. The V19 OpenAI adapter stays in the portal. No user database, API keys, real order history, local report snapshots or Kubernetes secrets are included. The backend still requires private service DNS, external secrets, storage and migrations. Analytics requires mounted reports and a delivery projection shared with the consumer. Gateway operations and simulator endpoints must stay private. Images are lab candidates pending integration and security review.

If the build fails inspect gh run view RUN_ID --log-failed. Never paste credentials or authorization headers. Do not rerun Terraform creation.
