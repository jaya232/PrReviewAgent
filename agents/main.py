"""
main.py - FastAPI server for agent orchestration

Receives PR review requests from Spring Boot backend,
runs multi-agent analysis via orchestrator.py,
returns aggregated findings
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import logging
from typing import Optional
import asyncio

from orchestrator import run_review_workflow, ReviewState

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="PR Review Agent API",
    description="Multi-agent system for automated PR review",
    version="1.0.0"
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "pr-review-agent",
        "version": "1.0.0"
    }


# Main analysis endpoint
@app.post("/analyze")
async def analyze_pr(request: dict) -> dict:
    """
    Analyze a PR using multi-agent system
    
    Request body:
    {
        "files": ["src/main.py", "tests/test_main.py"],
        "owner": "username",
        "repo": "reponame",
        "pr_number": 42,
        "sha": "abc123def456"
    }
    
    Response:
    {
        "code_quality": {
            "issues": ["..."]
        },
        "security": {
            "vulnerabilities": ["..."]
        },
        "test_coverage": {
            "gaps": ["..."]
        },
        "all_issues": ["..."]
    }
    """
    
    try:
        # Validate request
        required_fields = ["files", "owner", "repo", "pr_number", "sha"]
        for field in required_fields:
            if field not in request:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required field: {field}"
                )
        
        # Build review state
        state = ReviewState(
            files=request["files"],
            owner=request["owner"],
            repo=request["repo"],
            pr_number=request["pr_number"],
            sha=request["sha"],
            code_quality_issues=[],
            security_issues=[],
            test_coverage_gaps=[],
            all_issues=[]
        )
        
        logger.info(f"Processing PR review for {state['owner']}/{state['repo']}#{state['pr_number']}")
        logger.info(f"Analyzing {len(state['files'])} changed files")
        
        # Run the workflow
        result = await run_review_workflow(state)
        
        logger.info(f"Review complete. Found {len(result.get('all_issues', []))} total issues")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during analysis: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@app.post("/webhook/github")
async def github_webhook(request: dict) -> dict:
    """
    Direct GitHub webhook handler (alternative to Spring Boot)
    Useful for testing or direct integration
    """
    try:
        # Extract PR data
        pr_data = request.get("pull_request")
        if not pr_data:
            raise HTTPException(status_code=400, detail="No PR data in webhook")
        
        # Build state from webhook
        state = ReviewState(
            files=[],  # Would be populated from GitHub API call
            owner=pr_data["head"]["repo"]["owner"]["login"],
            repo=pr_data["head"]["repo"]["name"],
            pr_number=pr_data["number"],
            sha=pr_data["head"]["sha"],
            code_quality_issues=[],
            security_issues=[],
            test_coverage_gaps=[],
            all_issues=[]
        )
        
        # Run analysis
        result = await run_review_workflow(state)
        
        return {
            "status": "complete",
            "pr": f"{state['owner']}/{state['repo']}#{state['pr_number']}",
            "findings": result
        }
        
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/{owner}/{repo}/{pr_number}")
async def get_review_status(owner: str, repo: str, pr_number: int):
    """
    Get status of a PR review (implementation-specific)
    """
    return {
        "owner": owner,
        "repo": repo,
        "pr_number": pr_number,
        "status": "pending"  # Would query from cache/database
    }


@app.get("/")
async def root():
    """Root endpoint - API documentation"""
    return {
        "service": "PR Review Agent",
        "endpoints": {
            "health": "/health",
            "analyze": "POST /analyze",
            "webhook": "POST /webhook/github",
            "status": "GET /status/{owner}/{repo}/{pr_number}",
            "docs": "/docs"
        }
    }


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    
    # Run the server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
