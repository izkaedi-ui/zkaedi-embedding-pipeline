#!/usr/bin/env python3
"""
Start Universal Faucet Server
============================

Simple script to start the Universal Faucet API server.
"""

import sys
import uvicorn
import logging

# Add current directory to path
sys.path.append('.')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def start_server():
    """Start the Universal Faucet API server."""
    try:
        logger.info("🚀 Starting Universal Faucet API Server...")
        
        # Import the FastAPI app
        from src.api import app
        
        logger.info("✅ FastAPI app loaded successfully")
        logger.info("🌐 Server will be available at: http://localhost:8000")
        logger.info("📚 API Documentation: http://localhost:8000/docs")
        logger.info("🔍 Health Check: http://localhost:8000/health")
        
        # Start the server
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            reload=False
        )
        
    except ImportError as e:
        logger.error(f"❌ Import Error: {e}")
        logger.error("Make sure you're in the universal_faucet directory")
        return False
        
    except Exception as e:
        logger.error(f"❌ Server Error: {e}")
        return False

if __name__ == "__main__":
    success = start_server()
    sys.exit(0 if success else 1) 