output "ecr_backend_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecr_frontend_url" {
  value = aws_ecr_repository.frontend.repository_url
}

output "s3_datalake_bucket" {
  value = aws_s3_bucket.datalake.bucket
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}
