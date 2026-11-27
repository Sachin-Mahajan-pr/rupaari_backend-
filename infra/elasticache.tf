# --- ElastiCache Redis Cluster (Multi-AZ with Auto-Failover) ---

resource "aws_elasticache_subnet_group" "redis" {
  name        = "${var.project_name}-redis-subnet-group"
  subnet_ids  = aws_subnet.private_data[*].id
  description = "Subnet group for RUPAARI Redis cache and Celery broker"
}

resource "aws_security_group" "redis" {
  name        = "${var.project_name}-redis-sg"
  description = "Allow inbound Redis traffic from ECS application tier only"
  vpc_id      = aws_vpc.main.id

  ingress {
    description     = "Redis port 6379 from ECS App Tasks"
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs_app.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-redis-sg"
  }
}

resource "aws_elasticache_parameter_group" "redis7" {
  name   = "${var.project_name}-redis7-params"
  family = "redis7"

  parameter {
    name  = "maxmemory-policy"
    value = "volatile-lru"
  }
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id          = "${var.project_name}-redis-${var.environment}"
  description                   = "RUPAARI Redis for Celery Broker, Result Backend, and Caching"
  node_type                     = var.redis_node_type
  num_cache_clusters            = 2
  automatic_failover_enabled    = true
  multi_az_enabled              = true
  engine                        = "redis"
  engine_version                = "7.0"
  port                          = 6379
  parameter_group_name          = aws_elasticache_parameter_group.redis7.name
  subnet_group_name             = aws_elasticache_subnet_group.redis.name
  security_group_ids            = [aws_security_group.redis.id]
  at_rest_encryption_enabled    = true
  transit_encryption_enabled   = true
  auth_token                    = random_password.redis_auth.result
  snapshot_retention_limit      = 7
  snapshot_window               = "19:30-20:30"  # 01:00-02:00 IST

  tags = {
    Name = "${var.project_name}-redis"
  }
}

resource "random_password" "redis_auth" {
  length  = 32
  special = false
}

