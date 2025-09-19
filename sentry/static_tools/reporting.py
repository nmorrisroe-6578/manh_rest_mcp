"""
Reporting tools for Project Sentry.
Generates structured test reports from execution logs.
"""

from typing import List
from pydantic import BaseModel, Field
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class GenerateTestReportParams(BaseModel):
    """Parameters for generating a test report."""
    log: List[str] = Field(..., description="List of test execution steps and their outcomes")
    test_name: str = Field(default="API Test", description="Name of the test being reported")
    session_id: str = Field(..., description="Session ID for the test execution")


def generate_test_report(params: GenerateTestReportParams) -> dict:
    """
    Generate a structured markdown test report from execution logs.
    
    This tool takes a list of test steps and outcomes and formats them into a
    professional test report suitable for documentation or defect tracking.
    """
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Build the markdown report
        report_lines = [
            f"# Test Report: {params.test_name}",
            "",
            f"**Execution Date:** {timestamp}",
            f"**Session ID:** {params.session_id}",
            f"**Total Steps:** {len(params.log)}",
            "",
            "## Test Execution Steps",
            ""
        ]
        
        # Process each log entry
        success_count = 0
        failure_count = 0
        
        for i, step in enumerate(params.log, 1):
            # Determine if step was successful based on common indicators
            is_success = any(indicator in step.lower() for indicator in [
                "success", "created", "updated", "deleted", "retrieved", "200", "201", "204"
            ])
            is_failure = any(indicator in step.lower() for indicator in [
                "error", "failed", "exception", "400", "401", "403", "404", "500"
            ])
            
            if is_success and not is_failure:
                status = "✅ PASS"
                success_count += 1
            elif is_failure:
                status = "❌ FAIL"
                failure_count += 1
            else:
                status = "ℹ️ INFO"
            
            report_lines.extend([
                f"### Step {i}: {status}",
                f"```",
                step,
                f"```",
                ""
            ])
        
        # Add summary
        total_steps = len(params.log)
        other_count = total_steps - success_count - failure_count
        
        report_lines.extend([
            "## Test Summary",
            "",
            f"- **Total Steps:** {total_steps}",
            f"- **Passed:** {success_count}",
            f"- **Failed:** {failure_count}",
            f"- **Info/Other:** {other_count}",
            "",
            f"**Overall Result:** {'❌ FAILED' if failure_count > 0 else '✅ PASSED'}",
            ""
        ])
        
        # Add recommendations if there were failures
        if failure_count > 0:
            report_lines.extend([
                "## Recommendations",
                "",
                "- Review failed steps for error details",
                "- Check API endpoint availability and authentication",
                "- Verify request parameters and data formats",
                "- Consider retrying failed operations",
                ""
            ])
        
        report_content = "\n".join(report_lines)
        
        logger.info(f"Generated test report for session {params.session_id}")
        
        return {
            "success": True,
            "report": report_content,
            "summary": {
                "test_name": params.test_name,
                "session_id": params.session_id,
                "timestamp": timestamp,
                "total_steps": total_steps,
                "passed": success_count,
                "failed": failure_count,
                "overall_result": "FAILED" if failure_count > 0 else "PASSED"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to generate test report: {e}")
        return {
            "success": False,
            "error": str(e),
            "session_id": params.session_id
        }
