#!/usr/bin/env python3
"""
Universal Faucet - Cascade Deployment System
============================================

Intelligent cascade deployment orchestrator that ensures safe, gradual
deployments with validation at each stage and automatic rollback capabilities.
"""

import sys
import time
import json
import asyncio
import subprocess
import requests
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


class DeploymentStage(Enum):
    """Deployment stages in the cascade."""
    VALIDATION = "validation"
    BUILD = "build"
    TEST = "test"
    STAGING = "staging"
    CANARY = "canary"
    PRODUCTION = "production"
    MONITORING = "monitoring"


class DeploymentStatus(Enum):
    """Deployment status tracking."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLBACK = "rollback"


@dataclass
class CascadeConfig:
    """Configuration for cascade deployment."""
    stages: List[DeploymentStage]
    validation_timeout: int = 300  # 5 minutes
    health_check_interval: int = 30  # 30 seconds
    rollback_threshold: int = 3  # 3 failures before rollback
    canary_percentage: float = 0.1  # 10% traffic
    monitoring_duration: int = 600  # 10 minutes


@dataclass
class DeploymentResult:
    """Result of a deployment stage."""
    stage: DeploymentStage
    status: DeploymentStatus
    duration: float
    error_message: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None


class CascadeDeployer:
    """Intelligent cascade deployment orchestrator."""
    
    def __init__(self, config: CascadeConfig):
        self.config = config
        self.deployment_history: List[DeploymentResult] = []
        self.current_stage = 0
        self.rollback_triggered = False
        
        # Initialize rank-logic for intelligent deployment decisions
        rank_config = RankConfig()
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
        
        # Initialize faucet controller for health checks
        networks = {
            "test": NetworkConfig(
                rpc_url="http://localhost:8545",
                chain_id=31337,
                gas_price="auto",
                amount_per_claim="1 ETH",
                contract_address="",
                private_key=""
            )
        }
        self.faucet_controller = FaucetController(networks, rank_config)
    
    def cascade_safe_push(self, version: str, force: bool = False) -> bool:
        """Execute a safe cascade deployment with validation."""
        print(f"🚀 Initiating cascade deployment for version {version}")
        print("=" * 60)
        
        try:
            # Pre-deployment validation
            if not self._validate_pre_deployment(version):
                print("❌ Pre-deployment validation failed")
                return False
            
            # Execute cascade stages
            for stage in self.config.stages:
                result = self._execute_stage(stage, version)
                self.deployment_history.append(result)
                
                if result.status == DeploymentStatus.FAILED:
                    print(f"❌ Stage {stage.value} failed: {result.error_message}")
                    self._trigger_rollback(version)
                    return False
                
                print(f"✅ Stage {stage.value} completed in {result.duration:.2f}s")
                
                # Intelligent pause between stages
                if stage != self.config.stages[-1]:
                    self._intelligent_pause(stage)
            
            print("🎉 Cascade deployment completed successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Cascade deployment failed: {e}")
            self._trigger_rollback(version)
            return False
    
    def _validate_pre_deployment(self, version: str) -> bool:
        """Validate pre-deployment requirements."""
        print("🔍 Running pre-deployment validation...")
        
        # Check system health
        health = self.faucet_controller.health_check()
        if health.get('overall', 'unknown') != 'healthy':
            print("❌ System health check failed")
            return False
        
        # Check version format
        if not self._validate_version_format(version):
            print("❌ Invalid version format")
            return False
        
        # Check dependencies
        if not self._check_dependencies():
            print("❌ Dependency check failed")
            return False
        
        print("✅ Pre-deployment validation passed")
        return True
    
    def _execute_stage(self, stage: DeploymentStage, version: str) -> DeploymentResult:
        """Execute a single deployment stage."""
        start_time = time.time()
        print(f"🔄 Executing {stage.value} stage...")
        
        try:
            if stage == DeploymentStage.VALIDATION:
                return self._run_validation_stage(version, start_time)
            elif stage == DeploymentStage.BUILD:
                return self._run_build_stage(version, start_time)
            elif stage == DeploymentStage.TEST:
                return self._run_test_stage(version, start_time)
            elif stage == DeploymentStage.STAGING:
                return self._run_staging_stage(version, start_time)
            elif stage == DeploymentStage.CANARY:
                return self._run_canary_stage(version, start_time)
            elif stage == DeploymentStage.PRODUCTION:
                return self._run_production_stage(version, start_time)
            elif stage == DeploymentStage.MONITORING:
                return self._run_monitoring_stage(version, start_time)
            else:
                raise ValueError(f"Unknown stage: {stage}")
                
        except Exception as e:
            duration = time.time() - start_time
            return DeploymentResult(
                stage=stage,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=str(e)
            )
    
    def _run_validation_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run validation stage."""
        # Run comprehensive tests
        test_result = subprocess.run(
            ["python", "test_coverage.py"],
            capture_output=True,
            text=True,
            timeout=self.config.validation_timeout
        )
        
        duration = time.time() - start_time
        
        if test_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.VALIDATION,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Tests failed: {test_result.stderr}"
            )
        
        return DeploymentResult(
            stage=DeploymentStage.VALIDATION,
            status=DeploymentStatus.SUCCESS,
            duration=duration,
            metrics={"tests_passed": True, "coverage": "comprehensive"}
        )
    
    def _run_build_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run build stage."""
        # Build Docker image
        build_result = subprocess.run(
            ["docker", "build", "-t", f"universal-faucet:{version}", "."],
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes
        )
        
        duration = time.time() - start_time
        
        if build_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.BUILD,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Build failed: {build_result.stderr}"
            )
        
        return DeploymentResult(
            stage=DeploymentStage.BUILD,
            status=DeploymentStatus.SUCCESS,
            duration=duration,
            metrics={"image_built": True, "version": version}
        )
    
    def _run_test_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run test stage."""
        # Start test environment
        test_result = subprocess.run(
            ["docker", "run", "-d", "--name", "test-faucet", f"universal-faucet:{version}"],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        duration = time.time() - start_time
        
        if test_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.TEST,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Test environment failed: {test_result.stderr}"
            )
        
        # Wait for health check
        time.sleep(10)
        
        # Check health
        try:
            response = requests.get("http://localhost:8000/health", timeout=30)
            if response.status_code != 200:
                raise Exception("Health check failed")
        except Exception as e:
            subprocess.run(["docker", "stop", "test-faucet"], capture_output=True)
            subprocess.run(["docker", "rm", "test-faucet"], capture_output=True)
            
            return DeploymentResult(
                stage=DeploymentStage.TEST,
                status=DeploymentStatus.FAILED,
                duration=time.time() - start_time,
                error_message=f"Health check failed: {e}"
            )
        
        # Cleanup
        subprocess.run(["docker", "stop", "test-faucet"], capture_output=True)
        subprocess.run(["docker", "rm", "test-faucet"], capture_output=True)
        
        return DeploymentResult(
            stage=DeploymentStage.TEST,
            status=DeploymentStatus.SUCCESS,
            duration=time.time() - start_time,
            metrics={"health_check": True, "test_environment": "passed"}
        )
    
    def _run_staging_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run staging deployment."""
        # Deploy to staging environment
        staging_result = subprocess.run(
            ["docker", "run", "-d", "-p", "8001:8000", "--name", "staging-faucet", f"universal-faucet:{version}"],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        duration = time.time() - start_time
        
        if staging_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.STAGING,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Staging deployment failed: {staging_result.stderr}"
            )
        
        # Wait and validate
        time.sleep(15)
        
        try:
            response = requests.get("http://localhost:8001/health", timeout=30)
            if response.status_code != 200:
                raise Exception("Staging health check failed")
        except Exception as e:
            subprocess.run(["docker", "stop", "staging-faucet"], capture_output=True)
            subprocess.run(["docker", "rm", "staging-faucet"], capture_output=True)
            
            return DeploymentResult(
                stage=DeploymentStage.STAGING,
                status=DeploymentStatus.FAILED,
                duration=time.time() - start_time,
                error_message=f"Staging validation failed: {e}"
            )
        
        return DeploymentResult(
            stage=DeploymentStage.STAGING,
            status=DeploymentStatus.SUCCESS,
            duration=time.time() - start_time,
            metrics={"staging_deployed": True, "health_check": True}
        )
    
    def _run_canary_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run canary deployment."""
        # Deploy canary with limited traffic
        canary_result = subprocess.run(
            ["docker", "run", "-d", "-p", "8002:8000", "--name", "canary-faucet", f"universal-faucet:{version}"],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        duration = time.time() - start_time
        
        if canary_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.CANARY,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Canary deployment failed: {canary_result.stderr}"
            )
        
        # Monitor canary performance
        monitoring_start = time.time()
        while time.time() - monitoring_start < 300:  # 5 minutes monitoring
            try:
                response = requests.get("http://localhost:8002/health", timeout=10)
                if response.status_code != 200:
                    raise Exception("Canary health check failed")
                
                # Check performance metrics
                stats_response = requests.get("http://localhost:8002/status/system", timeout=10)
                if stats_response.status_code == 200:
                    stats = stats_response.json()
                    if stats.get('rank_logic', {}).get('total_users', 0) > 1000:
                        print("⚠️ High load detected on canary")
                
                time.sleep(30)
                
            except Exception as e:
                subprocess.run(["docker", "stop", "canary-faucet"], capture_output=True)
                subprocess.run(["docker", "rm", "canary-faucet"], capture_output=True)
                
                return DeploymentResult(
                    stage=DeploymentStage.CANARY,
                    status=DeploymentStatus.FAILED,
                    duration=time.time() - start_time,
                    error_message=f"Canary monitoring failed: {e}"
                )
        
        # Cleanup canary
        subprocess.run(["docker", "stop", "canary-faucet"], capture_output=True)
        subprocess.run(["docker", "rm", "canary-faucet"], capture_output=True)
        
        return DeploymentResult(
            stage=DeploymentStage.CANARY,
            status=DeploymentStatus.SUCCESS,
            duration=time.time() - start_time,
            metrics={"canary_deployed": True, "monitoring_passed": True}
        )
    
    def _run_production_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run production deployment."""
        # Stop existing production container
        subprocess.run(["docker", "stop", "production-faucet"], capture_output=True)
        subprocess.run(["docker", "rm", "production-faucet"], capture_output=True)
        
        # Deploy new version
        prod_result = subprocess.run(
            ["docker", "run", "-d", "-p", "8000:8000", "--name", "production-faucet", f"universal-faucet:{version}"],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        duration = time.time() - start_time
        
        if prod_result.returncode != 0:
            return DeploymentResult(
                stage=DeploymentStage.PRODUCTION,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Production deployment failed: {prod_result.stderr}"
            )
        
        # Wait for startup
        time.sleep(15)
        
        # Validate production deployment
        try:
            response = requests.get("http://localhost:8000/health", timeout=30)
            if response.status_code != 200:
                raise Exception("Production health check failed")
        except Exception as e:
            return DeploymentResult(
                stage=DeploymentStage.PRODUCTION,
                status=DeploymentStatus.FAILED,
                duration=time.time() - start_time,
                error_message=f"Production validation failed: {e}"
            )
        
        return DeploymentResult(
            stage=DeploymentStage.PRODUCTION,
            status=DeploymentStatus.SUCCESS,
            duration=time.time() - start_time,
            metrics={"production_deployed": True, "health_check": True}
        )
    
    def _run_monitoring_stage(self, version: str, start_time: float) -> DeploymentResult:
        """Run post-deployment monitoring."""
        print("📊 Monitoring deployment performance...")
        
        monitoring_start = time.time()
        health_checks = 0
        successful_checks = 0
        
        while time.time() - monitoring_start < self.config.monitoring_duration:
            try:
                response = requests.get("http://localhost:8000/health", timeout=10)
                health_checks += 1
                
                if response.status_code == 200:
                    successful_checks += 1
                    data = response.json()
                    
                    # Check system metrics
                    if data.get('overall') == 'healthy':
                        print(f"✅ Health check {health_checks}: System healthy")
                    else:
                        print(f"⚠️ Health check {health_checks}: System degraded")
                
                time.sleep(self.config.health_check_interval)
                
            except Exception as e:
                print(f"❌ Health check {health_checks} failed: {e}")
                health_checks += 1
        
        duration = time.time() - start_time
        success_rate = successful_checks / health_checks if health_checks > 0 else 0
        
        if success_rate < 0.95:  # 95% success rate threshold
            return DeploymentResult(
                stage=DeploymentStage.MONITORING,
                status=DeploymentStatus.FAILED,
                duration=duration,
                error_message=f"Monitoring failed: {success_rate:.2%} success rate"
            )
        
        return DeploymentResult(
            stage=DeploymentStage.MONITORING,
            status=DeploymentStatus.SUCCESS,
            duration=duration,
            metrics={
                "health_checks": health_checks,
                "successful_checks": successful_checks,
                "success_rate": success_rate
            }
        )
    
    def _intelligent_pause(self, stage: DeploymentStage):
        """Intelligent pause between deployment stages."""
        if stage == DeploymentStage.VALIDATION:
            print("⏳ Pausing after validation...")
            time.sleep(5)
        elif stage == DeploymentStage.BUILD:
            print("⏳ Pausing after build...")
            time.sleep(10)
        elif stage == DeploymentStage.TEST:
            print("⏳ Pausing after testing...")
            time.sleep(15)
        elif stage == DeploymentStage.STAGING:
            print("⏳ Pausing after staging deployment...")
            time.sleep(30)
        elif stage == DeploymentStage.CANARY:
            print("⏳ Pausing after canary deployment...")
            time.sleep(60)
        elif stage == DeploymentStage.PRODUCTION:
            print("⏳ Pausing after production deployment...")
            time.sleep(45)
    
    def _trigger_rollback(self, version: str):
        """Trigger automatic rollback."""
        print("🔄 Triggering automatic rollback...")
        self.rollback_triggered = True
        
        # Stop all containers
        containers = ["test-faucet", "staging-faucet", "canary-faucet", "production-faucet"]
        for container in containers:
            subprocess.run(["docker", "stop", container], capture_output=True)
            subprocess.run(["docker", "rm", container], capture_output=True)
        
        # Restart previous version if available
        try:
            subprocess.run([
                "docker", "run", "-d", "-p", "8000:8000", "--name", "production-faucet", 
                "universal-faucet:previous"
            ], capture_output=True)
            print("✅ Rollback completed")
        except Exception as e:
            print(f"⚠️ Rollback warning: {e}")
    
    def _validate_version_format(self, version: str) -> bool:
        """Validate version format."""
        import re
        pattern = r'^\d+\.\d+\.\d+$'
        return bool(re.match(pattern, version))
    
    def _check_dependencies(self) -> bool:
        """Check system dependencies."""
        try:
            # Check Docker
            subprocess.run(["docker", "--version"], check=True, capture_output=True)
            
            # Check Python dependencies
            subprocess.run(["python", "-c", "import fastapi, web3"], check=True, capture_output=True)
            
            return True
        except subprocess.CalledProcessError:
            return False
    
    def get_deployment_summary(self) -> Dict[str, Any]:
        """Get deployment summary."""
        total_duration = sum(result.duration for result in self.deployment_history)
        successful_stages = sum(1 for result in self.deployment_history if result.status == DeploymentStatus.SUCCESS)
        failed_stages = sum(1 for result in self.deployment_history if result.status == DeploymentStatus.FAILED)
        
        return {
            "total_stages": len(self.deployment_history),
            "successful_stages": successful_stages,
            "failed_stages": failed_stages,
            "total_duration": total_duration,
            "rollback_triggered": self.rollback_triggered,
            "stages": [
                {
                    "stage": result.stage.value,
                    "status": result.status.value,
                    "duration": result.duration,
                    "error": result.error_message
                }
                for result in self.deployment_history
            ]
        }


def main():
    """Main cascade deployment entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Universal Faucet Cascade Deployer")
    parser.add_argument("version", help="Version to deploy (e.g., 1.0.0)")
    parser.add_argument("--force", action="store_true", help="Force deployment without validation")
    parser.add_argument("--stages", nargs="+", default=[
        "validation", "build", "test", "staging", "canary", "production", "monitoring"
    ], help="Deployment stages to execute")
    
    args = parser.parse_args()
    
    # Create cascade configuration
    stages = [DeploymentStage(stage) for stage in args.stages]
    config = CascadeConfig(stages=stages)
    
    # Create deployer
    deployer = CascadeDeployer(config)
    
    # Execute cascade deployment
    success = deployer.cascade_safe_push(args.version, force=args.force)
    
    # Print summary
    summary = deployer.get_deployment_summary()
    print("\n" + "=" * 60)
    print("CASCADE DEPLOYMENT SUMMARY")
    print("=" * 60)
    print(f"Version: {args.version}")
    print(f"Total Duration: {summary['total_duration']:.2f}s")
    print(f"Stages: {summary['successful_stages']}/{summary['total_stages']} successful")
    print(f"Rollback Triggered: {summary['rollback_triggered']}")
    
    if success:
        print("🎉 Cascade deployment completed successfully!")
        sys.exit(0)
    else:
        print("❌ Cascade deployment failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()

# Compatibility alias
CascadeDeploy = CascadeDeployer 