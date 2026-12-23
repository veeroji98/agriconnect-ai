# AgriConnect V20 portal pipeline

Run from the root of your local lab or the extracted portal repository. Requires Python 3.10+, Java 21 JDK, Node 22 or 24, Bash and curl. No live accounts, lab processes or API keys required.

- bash ci-v20/run.sh test runs offline checks including paid budget and research Java tests, Python tests, UI simulations and release safeguards.
- bash ci-v20/run.sh export repeats those checks and creates .local/ci-v20/export/portal.zip with the reviewed portal sources, lab adapters and GitHub Actions workflow. Extract only this archive into an empty directory for a dedicated private repository. Review the file list and git diff before sharing. Never push the entire lab or its .local directory. A pattern scan can miss credentials.
- bash ci-v20/run.sh release requires the Nimbus dependency from the existing Mac cache or Maven Central. It verifies SHA-256, compiles the full portal and runs seven Java test programs. Success creates .local/ci-v20/release/portal.zip with classes, dependency, sources and a hash manifest. Verify in that directory using shasum -a 256 -c portal.sha256. Hashes detect accidental changes and do not establish publisher identity. Use only outputs of a successful run.
- To verify the running lab separately, run bash security-v19/run.sh verify and bash spring-v133/run.sh verify from the original lab. These checks require the running V19 portal.

The GitHub workflow runs for pull requests, main pushes and manual triggers. Only successful main runs outside pull requests upload a seven-day candidate. Keep ci-v20/workflow.yml and .github/workflows/portal.yml identical in the exported repository. When adding portal files update ci-v20/sources.txt and review for secrets. Keep secrets off pull request runners. Use protected branches and require the verify job before merging.

This is a portal release candidate for the existing lab. Keycloak, local Kubernetes, Spring services, databases and market snapshots remain external. The archive cannot start a cloud environment by itself. There is no public deployment, infrastructure provisioning or automated production promotion.
