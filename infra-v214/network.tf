variable "target_account_id" {
  type        = string
  description = "Intended account for future plans. Mock tests use a placeholder."
}
module "layout" {
  source            = "./layout"
  target_account_id = var.target_account_id
}
locals {
  tags     = { Project = "AgriConnect", Environment = "demo", ManagedBy = "Terraform" }
  segments = module.layout.segments
}
resource "aws_vpc" "demo" {
  cidr_block           = "10.42.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = merge(local.tags, { Name = "agri-demo" })
}
resource "aws_subnet" "segment" {
  for_each                = local.segments
  vpc_id                  = aws_vpc.demo.id
  availability_zone       = each.value.zone
  cidr_block              = each.value.cidr
  map_public_ip_on_launch = false
  tags                    = merge(local.tags, { Name = "agri-${each.key}" })
}
resource "aws_internet_gateway" "edge" {
  vpc_id = aws_vpc.demo.id
  tags   = merge(local.tags, { Name = "agri-edge" })
}
resource "aws_route_table" "edge" {
  vpc_id = aws_vpc.demo.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.edge.id
  }
  tags = merge(local.tags, { Name = "agri-edge" })
}
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.demo.id
  route  = []
  tags   = merge(local.tags, { Name = "agri-private" })
}
resource "aws_route_table_association" "segment" {
  for_each       = local.segments
  subnet_id      = aws_subnet.segment[each.key].id
  route_table_id = each.value.edge ? aws_route_table.edge.id : aws_route_table.private.id
}
output "network_preview" {
  value = local.segments
}
