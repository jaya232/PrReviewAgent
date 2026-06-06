"""
agents/test_coverage.py - Test coverage analysis agent using GPT-4

WHAT IT DOES:
- Detects new source files without corresponding tests
- Calculates test coverage % for changed code
- Uses GPT-4 to identify untested edge cases
- Recommends test scenarios for critical paths
- Returns coverage gaps and test suggestions

FLOW:
1. For each changed source file → check if test exists
2. If no test: GPT-4 suggests what should be tested
3. If test exists: estimate coverage % from test analysis
4. Flag coverage < 80% as gap
5. Return formatted recommendations
"""

import logging
import os
import json
from typing import TypedDict
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class TestCoverageGap(TypedDict):
    file: str
    coverage_percentage: int
    missing_tests: list[str]
    message: str


# Initialize GPT-4 LLM
llm = ChatOpenAI(model="gpt-4", temperature=0.2, api_key=os.getenv("OPENAI_API_KEY"))


async def test_coverage_agent(state) -> dict:
    """
    🧪 TEST COVERAGE AGENT
    
    Analyzes:
    - Missing test files for new/modified source code
    - Test coverage percentage per file
    - Untested code paths and edge cases
    - Critical functionality without tests
    - Test quality (mocking, fixtures, assertions)
    
    Uses GPT-4 to understand code intent and suggest relevant tests
    """
    files = state.get("files", [])
    gaps = []
    
    logger.info(f"[TEST COVERAGE] Analyzing test coverage for {len(files)} files using GPT-4")
    
    # Separate source files from test files
    source_files = [f for f in files if not _is_test_file(f)]
    test_files = [f for f in files if _is_test_file(f)]
    
    logger.info(f"[TEST COVERAGE] Found {len(source_files)} source files, {len(test_files)} test files")
    
    # STEP 1: Check for missing tests
    logger.info("[TEST COVERAGE] Step 1: Checking for missing test coverage")
    for source_file in source_files:
        logger.info(f"[TEST COVERAGE] Analyzing {source_file}")
        
        # Check if test file exists
        test_file = _find_corresponding_test(source_file)
        has_test = any(tf.startswith(_get_base_name(source_file)) or test_file in tf for tf in test_files)
        
        if not has_test:
            logger.info(f"[TEST COVERAGE] No tests found for {source_file}")
            gap_message = f"🚨 No tests found for {source_file}"
            gaps.append(gap_message)
        else:
            # STEP 2: Estimate coverage for files WITH tests
            logger.info(f"[TEST COVERAGE] Estimating coverage for {source_file}")
            try:
                coverage_data = await _analyze_coverage_with_gpt4(source_file, state)
                gaps.extend(coverage_data)
            except Exception as e:
                logger.error(f"[TEST COVERAGE] Error analyzing {source_file}: {str(e)}")
                gaps.append(f"⚠️ Error analyzing coverage for {source_file}")
    
    # STEP 3: Quality checks on test files
    logger.info("[TEST COVERAGE] Step 3: Checking test quality")
    test_quality_issues = await _check_test_quality(test_files)
    gaps.extend(test_quality_issues)
    
    # Format final output
    formatted_gaps = []
    for gap in gaps:
        if isinstance(gap, str):
            formatted_gaps.append(gap)
        else:
            formatted_gaps.append(str(gap))
    
    logger.info(f"[TEST COVERAGE] ✅ Found {len(formatted_gaps)} test coverage gaps/recommendations")
    
    return {
        "test_coverage_gaps": formatted_gaps,
    }


def _is_test_file(filepath: str) -> bool:
    """
    Determine if file is a test file
    """
    test_indicators = ['test_', '_test.', 'spec.', '.spec.', 'tests/', '__tests__/', 'test/', '.test.']
    return any(indicator in filepath.lower() for indicator in test_indicators)


def _find_corresponding_test(source_file: str) -> str:
    """
    Expected test file name for a source file
    """
    base = _get_base_name(source_file)
    ext = source_file.split('.')[-1]
    
    # Common test naming conventions
    test_patterns = [
        f"tests/test_{base}.{ext}",
        f"test/{base}_test.{ext}",
        f"{base}_test.{ext}",
        f"{base}.test.{ext}",
        f"{base}.spec.{ext}",
        f"__tests__/{base}.{ext}",
    ]
    
    return test_patterns[0]


def _get_base_name(filepath: str) -> str:
    """
    Extract base filename without extension
    """
    return filepath.split('/')[-1].split('.')[0]


async def _analyze_coverage_with_gpt4(source_file: str, state) -> list[str]:
    """
    GPT-4 analyzes code to:
    1. Estimate coverage percentage
    2. Identify untested code paths
    3. Suggest test scenarios
    
    STEP 1: Get source file content
    STEP 2: Send to GPT-4 with coverage checklist
    STEP 3: Parse response for coverage gaps
    """
    gaps = []
    
    try:
        # In production: fetch from GitHub API
        source_content = f"# Source file: {source_file}\n# (File content from GitHub)"
        
        # System prompt for coverage analysis
        system_prompt = """You are an expert test strategist. Analyze code for test coverage gaps.

Return JSON:
{
  "coverage_percentage": 0-100,
  "untested_paths": ["scenario 1", "scenario 2"],
  "edge_cases": ["edge case 1", "edge case 2"],
  "critical_missing_tests": ["test that must exist"]
}

Focus on:
1. **Happy Path**: Normal/expected execution
2. **Error Paths**: Exception handling, error cases
3. **Edge Cases**: Boundary conditions, null checks, empty inputs
4. **Integration**: Dependencies, external calls
5. **Security**: Input validation, authorization checks
6. **Performance**: Timeouts, large data handling"""

        user_message = f"""Source file: {source_file}

{source_content}

Analyze test coverage and return JSON."""

        logger.debug(f"[TEST COVERAGE] Calling GPT-4 for {source_file}")
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        response = await llm.apredict_messages(messages)
        response_text = response.content
        
        logger.debug(f"[TEST COVERAGE] GPT-4 response: {response_text[:200]}...")
        
        # Parse JSON response
        try:
            json_str = response_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            coverage_data = json.loads(json_str)
            
            # Build gap messages
            coverage_pct = coverage_data.get("coverage_percentage", 0)
            
            if coverage_pct < 80:
                gap_msg = f"📊 {source_file}: {coverage_pct}% coverage (target: 80%)"
                gaps.append(gap_msg)
            
            # Add untested paths
            untested = coverage_data.get("untested_paths", [])
            if untested:
                for path in untested[:3]:  # Top 3
                    gaps.append(f"  • Untested: {path}")
            
            # Add critical missing tests
            critical = coverage_data.get("critical_missing_tests", [])
            if critical:
                for test in critical:
                    gaps.append(f"  🔴 Critical: Add test for {test}")
        
        except json.JSONDecodeError as e:
            logger.error(f"[TEST COVERAGE] JSON parse error: {str(e)}")
            gaps.append(f"⚠️ Error analyzing coverage for {source_file}")
    
    except Exception as e:
        logger.error(f"[TEST COVERAGE] GPT-4 analysis error: {str(e)}")
    
    return gaps


async def _check_test_quality(test_files: list[str]) -> list[str]:
    """
    QUALITY CHECKS on test code itself
    
    Analyzes:
    - Tests without assertions
    - Duplicate test code (DRY violations)
    - Over-mocking (tests too brittle)
    - Missing error case tests
    """
    quality_issues = []
    
    logger.debug(f"[TEST COVERAGE] Checking quality of {len(test_files)} test files")
    
    for test_file in test_files:
        logger.debug(f"[TEST COVERAGE] Quality check on {test_file}")
        
        try:
            # In production: would fetch from GitHub
            test_content = f"# Test file: {test_file}\n# (Content from GitHub)"
            
            system_prompt = """You are a test quality expert. Analyze test code.

Return JSON:
{
  "issues": ["issue 1", "issue 2"],
  "suggestions": ["suggestion 1"]
}

Check for:
1. **Assertions**: Tests should have assertions
2. **Duplication**: Don't repeat test setup
3. **Mocking**: Over-mocking makes tests brittle
4. **Clarity**: Test names should describe what they test
5. **Isolation**: Tests should not depend on each other"""

            user_message = f"Analyze test quality:\n{test_content}"
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message)
            ]
            
            response = await llm.apredict_messages(messages)
            response_text = response.content
            
            # Parse and add issues
            try:
                json_str = response_text
                if "```json" in json_str:
                    json_str = json_str.split("```json")[1].split("```")[0]
                elif "```" in json_str:
                    json_str = json_str.split("```")[1].split("```")[0]
                
                quality_data = json.loads(json_str)
                issues = quality_data.get("issues", [])
                
                for issue in issues[:2]:  # Top 2
                    quality_issues.append(f"  ⚠️ {test_file}: {issue}")
            
            except json.JSONDecodeError:
                pass
        
        except Exception as e:
            logger.error(f"[TEST COVERAGE] Test quality check error: {str(e)}")
    
    return quality_issues
