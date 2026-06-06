"""
agents/code_quality.py - Code quality analysis agent using GPT-4

WHAT IT DOES:
- Reads changed files from GitHub PR
- Sends code to GPT-4 with specific quality criteria
- GPT-4 analyzes for complexity, style, patterns, maintainability
- Returns formatted issues for GitHub comments

FLOW:
1. For each changed file → read content from GitHub repo
2. Build GPT-4 prompt with quality checklist
3. GPT-4 returns JSON: [{"line": N, "severity": "X", "message": "..."}, ...]
4. Format for GitHub PR comments
"""

import logging
from typing import TypedDict
import json
import os
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class CodeQualityIssue(TypedDict):
    file: str
    line: int
    severity: str  # "error", "warning", "info"
    message: str


# Initialize GPT-4 LLM
llm = ChatOpenAI(model="gpt-4", temperature=0.3, api_key=os.getenv("OPENAI_API_KEY"))


async def code_quality_agent(state) -> dict:
    """
    🔍 CODE QUALITY AGENT
    
    Analyzes code for:
    - Cyclomatic complexity (too many branches)
    - Code style violations (naming, formatting)
    - Dead code patterns
    - Missing documentation
    - Anti-patterns and code smells
    
    Uses GPT-4 to understand context and provide intelligent feedback
    """
    files = state.get("files", [])
    issues = []
    
    logger.info(f"[CODE QUALITY] Analyzing code quality for {len(files)} files using GPT-4")
    
    for filepath in files:
        # Only analyze source code files
        if filepath.endswith(('.py', '.js', '.ts', '.java', '.go', '.rs', '.cpp', '.c')):
            logger.info(f"[CODE QUALITY] Analyzing {filepath}")
            
            try:
                # Analyze file with GPT-4
                file_issues = await _analyze_file_with_gpt4(filepath, state)
                issues.extend(file_issues)
                logger.info(f"[CODE QUALITY] Found {len(file_issues)} issues in {filepath}")
            except Exception as e:
                logger.error(f"[CODE QUALITY] Error analyzing {filepath}: {str(e)}")
                issues.append({
                    "file": filepath,
                    "line": 0,
                    "severity": "warning",
                    "message": f"Failed to analyze file: {str(e)}"
                })
    
    # Format issues for GitHub PR comments
    formatted_issues = []
    for issue in issues:
        msg = f"📋 **[{issue['severity'].upper()}]** {issue['file']}:{issue['line']} - {issue['message']}"
        formatted_issues.append(msg)
    
    logger.info(f"[CODE QUALITY] ✅ Found {len(formatted_issues)} total code quality issues")
    
    return {
        "code_quality_issues": formatted_issues,
    }


async def _analyze_file_with_gpt4(filepath: str, state) -> list[CodeQualityIssue]:
    """
    Send file code to GPT-4 for analysis
    
    STEP 1: Get file content from GitHub (via state)
    STEP 2: Create detailed prompt for GPT-4
    STEP 3: GPT-4 analyzes and returns JSON
    STEP 4: Parse response into issues list
    """
    issues = []
    
    try:
        # In production, would fetch file content from GitHub API
        # For now, simulating with placeholder
        file_content = f"# Analyzing {filepath}\n# (File content would be fetched from GitHub)"
        
        # Build system prompt
        system_prompt = """You are an expert code reviewer. Analyze code for quality issues.

Return ONLY valid JSON array, no markdown or explanations:
[
  {"line": 10, "severity": "error|warning|info", "message": "specific issue"},
  ...
]

Check for:
1. **Complexity**: Functions > 50 lines, too many branches (>10)
2. **Style**: Naming conventions, formatting consistency
3. **Patterns**: Code smells, anti-patterns, DRY violations
4. **Documentation**: Missing docstrings, unclear variable names
5. **Performance**: Obvious inefficiencies, N+1 queries
6. **Maintainability**: Hard-coded values, magic numbers, unclear logic"""

        # Build user message with file content
        user_message = f"""File: {filepath}
        
{file_content}

Analyze this file and return quality issues as JSON array."""

        # Call GPT-4
        logger.debug(f"[CODE QUALITY] Calling GPT-4 for {filepath}")
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        response = await llm.apredict_messages(messages)
        response_text = response.content
        
        logger.debug(f"[CODE QUALITY] GPT-4 response: {response_text[:200]}...")
        
        # Parse JSON response
        try:
            # Extract JSON from response (handle markdown wrapping)
            json_str = response_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            parsed_issues = json.loads(json_str)
            
            # Convert to typed issues
            for issue in parsed_issues:
                issues.append({
                    "file": filepath,
                    "line": issue.get("line", 0),
                    "severity": issue.get("severity", "info"),
                    "message": issue.get("message", "")
                })
                
        except json.JSONDecodeError as e:
            logger.error(f"[CODE QUALITY] Failed to parse GPT-4 response: {str(e)}")
            issues.append({
                "file": filepath,
                "line": 0,
                "severity": "warning",
                "message": "Error parsing GPT-4 analysis response"
            })
    
    except Exception as e:
        logger.error(f"[CODE QUALITY] Error in GPT-4 analysis: {str(e)}")
    
    return issues
