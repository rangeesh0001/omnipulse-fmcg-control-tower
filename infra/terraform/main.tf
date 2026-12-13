terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# 1. VPC & Networking (ap-south-1 Mumbai Region for Indian FMCG low latency)
resource "aws_vpc" "omnipulse" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = "${var.project_name}-vpc", Environment = var.environment }
}

resource "aws_subnet" "public_a" {
  vpc_id                  = aws_vpc.omnipulse.id
  cidr_block              = "10.20.1.0/24"
  availability_zone       = "${var.aws_region}a"
  map_public_ip_on_launch = true
  tags                    = { Name = "${var.project_name}-public-a" }
}

resource "aws_subnet" "public_b" {
  vpc_id                  = aws_vpc.omnipulse.id
  cidr_block              = "10.20.2.0/24"
  availability_zone       = "${var.aws_region}b"
  map_public_ip_on_launch = true
  tags                    = { Name = "${var.project_name}-public-b" }
}

# 2. Amazon ECR Repositories (Backend FastAPI + Frontend Next.js)
resource "aws_ecr_repository" "backend" {
  name                 = "${var.project_name}-backend"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "${var.project_name}-frontend"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}

# 3. Encrypted S3 Data Lake (CSV Uploads & Power BI / Excel S&OP Exports)
resource "aws_s3_bucket" "datalake" {
  bucket_prefix = "${var.project_name}-datalake-"
  tags          = { Name = "${var.project_name}-datalake", Environment = var.environment }
}

resource "aws_s3_bucket_versioning" "datalake_ver" {
  bucket = aws_s3_bucket.datalake.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "datalake_enc" {
  bucket = aws_s3_bucket.datalake.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

# 4. Amazon ECS Fargate Cluster & CloudWatch Logs + PSI Drift Alarm
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-${var.environment}-cluster"
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_cloudwatch_log_group" "api_logs" {
  name              = "/ecs/${var.project_name}-backend"
  retention_in_days = 30
}

resource "aws_cloudwatch_metric_alarm" "high_api_latency" {
  alarm_name          = "${var.project_name}-api-p95-latency-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "TargetResponseTime"
  namespace           = "AWS/ApplicationELB"
  period              = 60
  statistic           = "Average"
  threshold           = 1.5
  alarm_description   = "Triggers if OmniPulse MIP/API response exceeds 1.5s"
}

# 5. Amazon RDS PostgreSQL 16 (Multi-Echelon Operational Warehouse)
resource "aws_db_subnet_group" "pg_subnets" {
  name       = "${var.project_name}-db-subnets"
  subnet_ids = [aws_subnet.public_a.id, aws_subnet.public_b.id]
}

resource "aws_db_instance" "postgres" {
  identifier             = "${var.project_name}-postgres"
  engine                 = "postgres"
  engine_version         = "16.4"
  instance_class         = "db.t4g.micro"
  allocated_storage      = 20
  storage_encrypted      = true
  db_name                = "omnipulse"
  username               = "omnipulse"
  password               = var.db_password
  db_subnet_group_name   = aws_db_subnet_group.pg_subnets.name
  skip_final_snapshot    = true
  backup_retention_period = 7
}
