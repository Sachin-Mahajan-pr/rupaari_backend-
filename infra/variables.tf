variable "aws_region" {
  description = "AWS deployment region for RUPAARI"
  type        = string
  default     = "ap-south-1"
}

variable "environment" {
  description = "Deployment environment (staging, production)"
  type        = string
  default     = "production"
}

variable "project_name" {
  description = "Project name tag"
  type        = string
  default     = "rupaari"
}

variable "domain_name" {
  description = "Primary domain name for RUPAARI"
  type        = string
  default     = "rupaari.com"
}

variable "api_domain_name" {
  description = "API domain name"
  type        = string
  default     = "api.rupaari.com"
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.r6g.large"
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "rupaari_prod"
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "rupaari_admin"
}

variable "redis_node_type" {
  description = "ElastiCache Redis node type"
  type        = string
  default     = "cache.m6g.large"
}

variable "ecs_web_cpu" {
  description = "ECS Fargate Web task CPU units"
  type        = number
  default     = 1024
}

variable "ecs_web_memory" {
  description = "ECS Fargate Web task Memory in MB"
  type        = number
  default     = 2048
}

variable "ecs_web_desired_count" {
  description = "Desired number of web tasks"
  type        = number
  default     = 2
}

