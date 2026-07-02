import logging
from typing import List, Dict
from agent.llm_client import generate_text

logger = logging.getLogger(__name__)

EXECUTOR_PROMPT_TEMPLATE = """You are the Executor module of AutoDocAgent.
Your job is to generate a single detailed section for the business document being created.

Document Type: {document_type}
Original Request: {request}
Assumptions Made: {assumptions}

We are currently generating the section: "{current_task}"

Here is the context of what has been generated so far:
{previous_context}

Please write the complete content for this section.
Guidelines:
1. Make it professional, clear, and comprehensive. Do not write placeholders.
2. Use markdown formatting. Use bullet lists (`- `) where appropriate.
3. Use markdown tables (`| Column 1 | Column 2 |`) if this section contains structured data like timelines, risks, or responsibilities. This will be automatically rendered as a native Word table.
4. Output ONLY the content for this section. Do NOT repeat the section title in the body (the builder will add the title automatically). Do not add introductory conversational filler like "Here is the section you requested".
"""

def generate_section(
    request: str,
    document_type: str,
    current_task: str,
    assumptions: List[str],
    previous_sections: Dict[str, str]
) -> str:
    """Generates the content for a single planned section/task."""
    logger.info(f"Generating content for section: '{current_task}'")
    
    # Format previous context to guide LLM consistency
    previous_context = ""
    if previous_sections:
        previous_context_items = []
        for heading, content in previous_sections.items():
            # Truncate content to keep prompt size reasonable
            snippet = content[:300] + "..." if len(content) > 300 else content
            previous_context_items.append(f"Section [{heading}]:\n{snippet}")
        previous_context = "\n\n".join(previous_context_items)
    else:
        previous_context = "(No sections generated yet. This is the first section.)"
        
    assumptions_str = "\n".join([f"- {a}" for a in assumptions]) if assumptions else "None"
    
    prompt = EXECUTOR_PROMPT_TEMPLATE.format(
        document_type=document_type,
        request=request,
        assumptions=assumptions_str,
        current_task=current_task,
        previous_context=previous_context
    )
    
    try:
        content = generate_text(prompt, json_mode=False)
        return content.strip()
    except Exception as e:
        logger.error(f"Error executing task '{current_task}': {e}")
        return f"Content generation failed for section: {current_task}."
