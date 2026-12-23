variable "target_account_id" {
  description = "A real plan requires the intended AWS account ID. The test suite uses a dummy value."
  type        = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.target_account_id))
    error_message = "Use a 12 digit account ID."
  }
}

variable "zones" {
  type    = list(string)
  default = ["ap-south-1a", "ap-south-1b"]
  validation {
    condition     = length(distinct(var.zones)) == 2 && length(var.zones) == 2 && alltrue([for z in var.zones : can(regex("^ap-south-1[a-z]$", z))])
    error_message = "Provide two distinct Mumbai availability zones."
  }
}

locals {

  segments = { for index, key in ["edge-a", "edge-b", "private-a", "private-b"] : key => {
    zone = try(var.zones[index % 2], "invalid")
    cidr = cidrsubnet("10.42.0.0/16", 8, index)
    edge = index < 2
  } }
}
output "segments" { value = local.segments }
