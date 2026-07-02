import json
import re
import logging
from typing import Dict, Any, List
from agent.llm_client import generate_text

logger = logging.getLogger(__name__)

PLANNER_PROMPT_TEMPLATE = """You are the Planner module of AutoDocAgent, an autonomous business document generator.
Your job is to analyze the user's document generation request and decide on the best document type (e.g., Project Plan, Proposal, Meeting Minutes, Standard Operating Procedure (SOP), Feature Alignment Brief) and construct a step-by-step plan (4 to 6 sections) to build the document.

Request: "{request}"

If the request is ambiguous or lacks details (e.g. "we need something to align the team on the new feature"), make reasonable mock assumptions (e.g. assume a feature name, target team, and timeline) and explicitly list them under "assumptions". Do not fail; make creative assumptions to satisfy the request.

You MUST respond ONLY with a valid JSON object. Do not include markdown block syntax like ```json or any other text before/after. The JSON object must match this schema:
{{
  "document_type": "Name of the Document Type",
  "tasks": [
    "Task description 1: e.g. Define Project Scope and Objectives",
    "Task description 2: e.g. Generate Risk Assessment and Mitigation Plan",
    ...
  ],
  "assumptions": [
    "Assumption 1: e.g. Assumed the feature name is Nexus core",
    ...
  ]
}}
"""

DEFAULT_PLAN = {
    "document_type": "General Business Report",
    "tasks": [
        "Executive Summary",
        "Background and Analysis",
        "Key Findings and Recommendations",
        "Implementation Roadmap and Action Items"
    ],
    "assumptions": ["Assumed standard business report structure due to parsing fallback."]
}

def clean_json_text(text: str) -> str:
    """Cleans potential markdown headers and wrappers off the JSON text."""
    text = text.strip()
    # Strip markdown block wrappers
    if text.startswith("```"):
        # Find the index of the first newline
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline:]
        # Strip tailing ```
        if text.endswith("```"):
            text = text[:-3]
    text = text.strip()
    return text

def parse_json_safely(raw_text: str) -> Dict[str, Any]:
    """Tries to parse JSON from the raw LLM output, with regex fallback."""
    cleaned = clean_json_text(raw_text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("Standard JSON parsing failed. Trying regex extract.")
        
    # Try to find JSON block using regex
    try:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            json_str = match.group(0)
            return json.loads(json_str)
    except Exception as e:
        logger.error(f"Regex extraction failed: {e}")
        
    return DEFAULT_PLAN

def generate_plan(request_text: str) -> Dict[str, Any]:
    """Generates the document generation plan based on the user request."""
    # Check for empty request
    if not request_text or not request_text.strip():
        raise ValueError("Request text cannot be empty.")
        
    # Guardrail for too vague requests
    # If request is extremely short or vague, e.g. "make a document" or "something", we can flag it but continue
    is_vague = len(request_text.split()) < 3
    if is_vague:
        logger.warning(f"Request is too vague: '{request_text}'")
        # We can still proceed with a fallback default or a generalized request
        request_text = f"{request_text} (General Business Report)"
        
    prompt = PLANNER_PROMPT_TEMPLATE.format(request=request_text)
    
    try:
        raw_response = generate_text(prompt, json_mode=True)
        plan_data = parse_json_safely(raw_response)
        
        # Validate schema of parsed data
        if "document_type" not in plan_data or "tasks" not in plan_data:
            logger.warning("Parsed plan JSON missing required keys. Using default plan.")
            return DEFAULT_PLAN
            
        # Ensure tasks is a list of strings
        if not isinstance(plan_data["tasks"], list) or len(plan_data["tasks"]) == 0:
            plan_data["tasks"] = DEFAULT_PLAN["tasks"]
            
        if "assumptions" not in plan_data:
            plan_data["assumptions"] = []
            
        if is_vague:
            # Add note about guardrail fallback
            plan_data["assumptions"].append("Request was extremely vague. Assumed General Business Report framework.")
            
        return plan_data
        
    except Exception as e:
        logger.error(f"Error in generate_plan: {e}. Returning default plan.")
        return DEFAULT_PLAN
