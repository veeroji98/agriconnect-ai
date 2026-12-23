# AgriConnect V21.4 · Mumbai network preview

Run bash infra-v214/run.sh from the portal checkout. Install Terraform 1.9+ (1.x) if needed. Provider download requires network access and disk space. The workflow uses Terraform 1.12.2 and a locked AWS provider. Only infrastructure files and the preview workflow need to be committed. Never stage .terraform, state, saved plans, credentials or variable files.

The script first runs five provider-independent layout tests. Then it validates the AWS configuration and plans with a mock provider. It uses no paid AWS services and requests no cloud credentials. A GitHub-hosted run can consume Actions minutes. A passing preview does not establish account eligibility or prove real AWS authorization. No automatic deployment or apply is included.

## Routing plan

| Subnet | Mumbai zone | IPv4 range | Default route |
|---|---|---|---|
| edge-a | ap-south-1a | 10.42.0.0/24 | Internet gateway |
| edge-b | ap-south-1b | 10.42.1.0/24 | Internet gateway |
| private-a | ap-south-1a | 10.42.2.0/24 | None |
| private-b | ap-south-1b | 10.42.3.0/24 | None |

The 10.42.0.0/16 VPC has DNS enabled. Subnets retain local VPC connectivity. No public IPv4 is assigned automatically. Private subnets have no internet egress and cannot pull from public registries without additional connectivity. Network layout alone does not provide application isolation or high availability.

## Before any live plan

Confirm CIDR compatibility, availability zones, Free plan eligibility and remaining credits. Set up protected remote state and a separate least-privilege role with reviewed permissions. Keep the identity proof role unchanged. This directory has no approved live backend. Do not run apply. Recheck pricing before adding compute, NAT, managed databases, addresses or endpoints.

The preview creates no AWS resources. For future budgeting a single continuously allocated public IPv4 at USD 0.005/hour would be USD 3.65 per 730 hours before credits and taxes. No such address is in this design. See https://aws.amazon.com/vpc/pricing/ for pricing.
