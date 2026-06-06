"""
orchestrator.py - LangGraph state machine orchestrator

Builds and manages the multi-agent workflow:
- code_quality agent
- security agent  
- test_coverage agent

Uses LangGraph for deterministic state transitions and agent orchestration.
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
import operator
import logging

logger = logging.getLogger(__name__)


class ReviewState(TypedDict):
    """State schema for the review workflow"""
    files: list[str]
    owner: str
    repo: str
    pr_number: int
    sha: str
    
    # Agent outputs
    code_quality_issues: list[str]
    security_issues: list[str]
    test_coverage_gaps: list[str]
    
    # Final aggregated output
    all_issues: Annotated[list[str], operator.add]


def build_review_graph():
    """
    Build the LangGraph state graph for PR review workflow
    
    Flow:
    1. code_quality_agent → analyzes code style, complexity, patterns
    2. security_agent → scans for vulnerabilities, auth issues
    3. test_coverage_agent → checks test coverage gaps
    4. aggregate_findings → combines all results
    """
    
    workflow = StateGraph(ReviewState)
    
    # Import agents (lazy import to avoid circular dependencies)
    from agents.code_quality import code_quality_agent
    from agents.security import security_agent
    from agents.test_coverage import test_coverage_agent
    
    # Add nodes
    workflow.add_node("code_quality", code_quality_agent)
    workflow.add_node("security", security_agent)
    workflow.add_node("test_coverage", test_coverage_agent)
    workflow.add_node("aggregate", aggregate_findings)
    
    # Set entry point
    workflow.set_entry_point("code_quality")
    
    # Add edges (parallel execution with aggregation)
    workflow.add_edge("code_quality", "security")
    workflow.add_edge("security", "test_coverage")
    workflow.add_edge("test_coverage", "aggregate")
    workflow.add_edge("aggregate", END)
    
    # Compile the graph
    return workflow.compile()


def aggregate_findings(state: ReviewState) -> ReviewState:
    """
    Aggregate findings from all agents into a single list
    """
    all_issues = []
    
    if state.get("code_quality_issues"):
        all_issues.extend(state["code_quality_issues"])
    
    if state.get("security_issues"):
        all_issues.extend(state["security_issues"])
    
    if state.get("test_coverage_gaps"):
        all_issues.extend(state["test_coverage_gaps"])
    
    logger.info(f"Aggregated {len(all_issues)} issues")
    
    return {
        "all_issues": all_issues,
        "code_quality_issues": state.get("code_quality_issues", []),
        "security_issues": state.get("security_issues", []),
        "test_coverage_gaps": state.get("test_coverage_gaps", []),
    }


async def run_review_workflow(state: ReviewState) -> dict:
    """
    Execute the complete review workflow
    
    Args:
        state: ReviewState with files, owner, repo, pr_number, sha
        
    Returns:
        dict with aggregated findings
    """
    graph = build_review_graph()
    
    logger.info(f"Starting review for {state['owner']}/{state['repo']} PR#{state['pr_number']}")
    logger.info(f"Analyzing {len(state['files'])} changed files")
    
    # Run the workflow
    result = await graph.ainvoke(state)
    
    return {
        "code_quality": {"issues": result.get("code_quality_issues", [])},
        "security": {"vulnerabilities": result.get("security_issues", [])},
        "test_coverage": {"gaps": result.get("test_coverage_gaps", [])},
        "all_issues": result.get("all_issues", []),
    }


if __name__ == "__main__":
    # Test run
    import asyncio
    
    test_state = ReviewState(
        files=["src/main.py", "tests/test_main.py"],
        owner="testowner",
        repo="testrepo",
        pr_number=1,
        sha="abc123",
        code_quality_issues=[],
        security_issues=[],
        test_coverage_gaps=[],
        all_issues=[],
    )
    
    result = asyncio.run(run_review_workflow(test_state))
    print(f"Review result: {result}")
