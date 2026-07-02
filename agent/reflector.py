import json
import logging
from typing import Dict, Any, List
from agent.llm_client import generate_text
from agent.executor import generate_section
from agent.planner import parse_json_safely

logger = logging.getLogger(__name__)

REFLECTOR_PROMPT_TEMPLATE = """You are the Reflector (Self-Check) module of AutoDocAgent.
Your job is to check the work done by the Executor and determine if the generated sections satisfy the original user request.

Original User Request: "{request}"
Document Type: {document_type}
Assumptions Made: {assumptions}

Here are the sections generated so far:
{generated_sections_summary}

Please review the generated work.
1. Does it fully satisfy the user's original request?
2. Are there any critical missing sections that are standard for this type of document or explicitly requested?
   Example: If the request is about alignment, is there an "Owner Responsibilities" section? If it's a project plan, is there a "Timeline" or "Risk Assessment"?
3. Is any section too short or weak?

Respond ONLY with a JSON object. Do not include markdown code block syntax like ```json.
The JSON object must match this schema:
{{
  "is_complete": true or false,
  "missing_or_weak_sections": [
    "Name of section to generate or refine"
  ],
  "notes": "Explanation of your review (e.g. 'All required sections present' or 'Missing Roles/Responsibilities section')."
}}
"""

def reflect_and_refine(
    request: str,
    document_type: str,
    assumptions: List[str],
    generated_sections: Dict[str, str]
) -> Dict[str, Any]:
    """
    Evaluates the generated content, performs targeted retries for any gaps,
    and returns the final sections and reflection notes.
    """
    logger.info("Starting document self-reflection check...")
    
    # 1. Summarize current sections for LLM review
    summary_items = []
    for heading, content in generated_sections.items():
        snippet = content[:200] + "..." if len(content) > 200 else content
        summary_items.append(f"Section Heading: {heading}\nContent Preview: {snippet}")
    generated_sections_summary = "\n\n".join(summary_items)
    
    assumptions_str = "\n".join([f"- {a}" for a in assumptions]) if assumptions else "None"
    
    prompt = REFLECTOR_PROMPT_TEMPLATE.format(
        request=request,
        document_type=document_type,
        assumptions=assumptions_str,
        generated_sections_summary=generated_sections_summary
    )
    
    try:
        raw_response = generate_text(prompt, json_mode=True)
        reflection_data = parse_json_safely(raw_response)
        
        is_complete = reflection_data.get("is_complete", True)
        missing_sections = reflection_data.get("missing_or_weak_sections", [])
        notes = reflection_data.get("notes", "All sections validated.")
        
        logger.info(f"Reflection result: is_complete={is_complete}, missing_sections={missing_sections}")
        
        if not is_complete and missing_sections:
            logger.info("Reflection identified gaps. Starting targeted retry...")
            reflection_notes_list = [f"Initial check: {notes}"]
            
            # Loop over missing/weak sections and generate them
            for missing_section in missing_sections:
                logger.info(f"Targeted retry: generating missing section '{missing_section}'")
                
                # Execute generation for this specific section
                new_content = generate_section(
                    request=request,
                    document_type=document_type,
                    current_task=missing_section,
                    assumptions=assumptions,
                    previous_sections=generated_sections
                )
                
                # Add/overwrite in generated sections
                generated_sections[missing_section] = new_content
                reflection_notes_list.append(f"Successfully generated missing section: '{missing_section}'")
                
            final_notes = " | ".join(reflection_notes_list)
            return {
                "sections": generated_sections,
                "reflection_notes": final_notes,
                "gaps_found": True
            }
        else:
            return {
                "sections": generated_sections,
                "reflection_notes": f"All required sections present. {notes}",
                "gaps_found": False
            }
            
    except Exception as e:
        logger.error(f"Error during reflection phase: {e}. Skipping refinement.")
        return {
            "sections": generated_sections,
            "reflection_notes": f"Reflection skipped due to internal error: {e}",
            "gaps_found": False
        }
