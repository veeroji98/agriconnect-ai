variables { target_account_id = "000000000000" }
run "layout" {
  command = plan
  assert {
    condition     = length(output.segments) == 4 && alltrue([for i, k in ["edge-a", "edge-b", "private-a", "private-b"] : output.segments[k].cidr == "10.42.${i}.0/24" && output.segments[k].zone == var.zones[i % 2] && output.segments[k].edge == (i < 2)])
    error_message = "Unexpected CIDR, zone or routing class."
  }
}
run "reject_empty" {
  command = plan
  variables { zones = [] }
  expect_failures = [var.zones]
}
run "reject_wrong_region" {
  command = plan
  variables { zones = ["ap-south-1a", "us-east-1a"] }
  expect_failures = [var.zones]
}
run "reject_single_zone" {
  command = plan
  variables { zones = ["ap-south-1a", "ap-south-1a"] }
  expect_failures = [var.zones]
}
run "reject_bad_account" {
  command = plan
  variables { target_account_id = "unconfigured" }
  expect_failures = [var.target_account_id]
}
