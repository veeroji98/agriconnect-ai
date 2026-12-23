mock_provider "aws" {}
variables {
  target_account_id = "000000000000"
}
run "mumbai_layout" {
  command = plan
  assert {
    condition     = length(aws_subnet.segment) == 4 && length(distinct([for s in aws_subnet.segment : s.cidr_block])) == 4 && alltrue([for s in aws_subnet.segment : !s.map_public_ip_on_launch])
    error_message = "Expected four unique subnets without automatic public addresses."
  }
  assert {
    condition     = length(aws_route_table.private.route) == 0 && length(aws_route_table_association.segment) == 4
    error_message = "Private networks must have no explicit routes and every subnet must have a routing table."
  }
  assert {
    condition     = alltrue([for zone in ["ap-south-1a", "ap-south-1b"] : length([for s in local.segments : s if s.zone == zone && s.edge]) == 1 && length([for s in local.segments : s if s.zone == zone && !s.edge]) == 1])
    error_message = "Each zone needs one edge and one isolated subnet."
  }
}
