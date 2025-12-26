from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import asyncio
from datetime import datetime

from .health_monitor import get_health_monitor, run_health_checks, get_system_metrics, get_health_summary
from .enhanced_logger import log_system_event

router = APIRouter(prefix="/health", tags=["health"])

@router.get("/", summary="Overall system health")
async def health_status() -> Dict[str, Any]:
    """Get overall system health status"""
    try:
        checks = await run_health_checks()
        
        # Determine overall status
        statuses = [check.status for check in checks]
        overall_status = "healthy"
        
        if "critical" in statuses:
            overall_status = "critical"
        elif "warning" in statuses:
            overall_status = "warning"
            
        return {
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "checks": len(checks),
            "healthy": len([s for s in statuses if s == "healthy"]),
            "warnings": len([s for s in statuses if s == "warning"]),
            "critical": len([s for s in statuses if s == "critical"]),
            "uptime": get_health_monitor().get_current_metrics().uptime_seconds
        }
        
    except Exception as e:
        log_system_event('HEALTH_ENDPOINT_ERROR', f"Health status endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/detailed", summary="Detailed health checks")
async def detailed_health() -> Dict[str, Any]:
    """Get detailed health check results"""
    try:
        checks = await run_health_checks()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "checks": [
                {
                    "name": check.name,
                    "status": check.status,
                    "message": check.message,
                    "value": check.value,
                    "threshold": check.threshold,
                    "timestamp": check.timestamp.isoformat() if check.timestamp else None
                }
                for check in checks
            ]
        }
        
    except Exception as e:
        log_system_event('HEALTH_DETAILED_ERROR', f"Detailed health endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics", summary="System metrics")
async def system_metrics() -> Dict[str, Any]:
    """Get current system metrics"""
    try:
        metrics = get_system_metrics()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": metrics.cpu_percent,
            "memory_percent": metrics.memory_percent,
            "disk_percent": metrics.disk_percent,
            "network_connections": metrics.network_connections,
            "uptime_seconds": metrics.uptime_seconds,
            "uptime_hours": metrics.uptime_seconds / 3600,
            "database_size_mb": metrics.database_size_mb,
            "log_size_mb": metrics.log_size_mb,
            "active_trades": metrics.active_trades,
            "last_trade_time": metrics.last_trade_time.isoformat() if metrics.last_trade_time else None
        }
        
    except Exception as e:
        log_system_event('METRICS_ENDPOINT_ERROR', f"Metrics endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/summary", summary="Health summary with history")
async def health_summary() -> Dict[str, Any]:
    """Get comprehensive health summary"""
    try:
        summary = get_health_summary()
        return {
            "timestamp": datetime.now().isoformat(),
            **summary
        }
        
    except Exception as e:
        log_system_event('HEALTH_SUMMARY_ERROR', f"Health summary endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/check/{check_name}", summary="Individual health check")
async def individual_check(check_name: str) -> Dict[str, Any]:
    """Get results for a specific health check"""
    try:
        checks = await run_health_checks()
        
        for check in checks:
            if check.name == check_name:
                return {
                    "name": check.name,
                    "status": check.status,
                    "message": check.message,
                    "value": check.value,
                    "threshold": check.threshold,
                    "timestamp": check.timestamp.isoformat() if check.timestamp else None
                }
                
        raise HTTPException(status_code=404, detail=f"Health check '{check_name}' not found")
        
    except HTTPException:
        raise
    except Exception as e:
        log_system_event('INDIVIDUAL_CHECK_ERROR', f"Individual check endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/run-checks", summary="Trigger health checks")
async def trigger_health_checks() -> Dict[str, Any]:
    """Manually trigger health checks"""
    try:
        log_system_event('HEALTH_CHECK_TRIGGERED', "Health checks manually triggered via API")
        checks = await run_health_checks()
        
        return {
            "message": "Health checks completed",
            "timestamp": datetime.now().isoformat(),
            "total_checks": len(checks),
            "results": [
                {
                    "name": check.name,
                    "status": check.status,
                    "message": check.message
                }
                for check in checks
            ]
        }
        
    except Exception as e:
        log_system_event('HEALTH_TRIGGER_ERROR', f"Health check trigger failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Kubernetes/Docker health check endpoints
@router.get("/live", summary="Liveness probe")
async def liveness_probe():
    """Kubernetes liveness probe endpoint"""
    return {"status": "alive", "timestamp": datetime.now().isoformat()}

@router.get("/ready", summary="Readiness probe")
async def readiness_probe():
    """Kubernetes readiness probe endpoint"""
    try:
        # Quick health checks for readiness
        checks = await run_health_checks()
        critical_issues = [c for c in checks if c.status == "critical"]
        
        if critical_issues:
            raise HTTPException(
                status_code=503, 
                detail=f"System not ready: {len(critical_issues)} critical issues"
            )
            
        return {
            "status": "ready", 
            "timestamp": datetime.now().isoformat(),
            "checks_passed": len(checks) - len(critical_issues)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Readiness check failed: {e}")