import os
import time
import logging
from typing import Optional
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Check which provider to use
PROVIDER = os.getenv("LLM_PROVIDER", "").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Initialize SDKs if keys are present
has_gemini = False
has_groq = False

if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        has_gemini = True
        logger.info("Gemini client successfully configured.")
    except ImportError:
        logger.warning("google-generativeai package not installed or failed to import.")

if GROQ_API_KEY:
    try:
        from openai import OpenAI
        groq_client = OpenAI(
            api_key=GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1"
        )
        has_groq = True
        logger.info("Groq client successfully configured.")
    except ImportError:
        logger.warning("openai package not installed or failed to import.")

# Set default provider if not specified
if not PROVIDER:
    if has_gemini:
        PROVIDER = "gemini"
    elif has_groq:
        PROVIDER = "groq"
    else:
        PROVIDER = "mock"
        logger.warning("No LLM API keys found. Defaulting to mock LLM provider.")

logger.info(f"Using active LLM provider: {PROVIDER}")


def mock_generate_text(prompt: str, json_mode: bool = False) -> str:
    """
    Mock LLM provider that generates reasonable mock responses for standard and ambiguous requests.
    Used as a fallback if API calls fail or keys are not provided.
    """
    logger.info("Generating response using Mock LLM...")
    prompt_lower = prompt.lower()
    
    # Task 1: Planner request
    if "json list of 4-6 concrete tasks" in prompt_lower or "planner" in prompt_lower:
        # Extract the user's specific request to avoid matching general template keywords like "Meeting Minutes"
        user_request = prompt_lower
        if 'request: "' in prompt_lower:
            parts = prompt_lower.split('request: "')
            if len(parts) > 1:
                user_request = parts[1].split('"')[0]
        elif 'request: "' in prompt_lower:
            parts = prompt_lower.split('request: "')
            if len(parts) > 1:
                user_request = parts[1].split('"')[0]
        
        if "meeting minutes" in user_request:
            return """{
  "document_type": "Meeting Minutes",
  "tasks": [
    "Identify Attendees and Meeting Details",
    "Summarize Agenda and Product Roadmap Discussion",
    "List Key Decisions Made",
    "Outline Action Items and Next Steps"
  ],
  "assumptions": []
}"""
        elif "align" in user_request or "new feature" in user_request or "ambiguous" in user_request:
            return """{
  "document_type": "Feature Alignment Brief",
  "tasks": [
    "Define Feature Overview and Objectives",
    "Outline Key Requirements and Use Cases",
    "Create Implementation Phases and Timeline"
  ],
  "assumptions": [
    "Assumed feature name is 'Project Nexus Core Migration'",
    "Assumed target audience is cross-functional Engineering & Product teams",
    "Assumed implementation timeline is Q3-Q4"
  ]
}"""
        else:
            return """{
  "document_type": "Project Plan",
  "tasks": [
    "Define Project Scope and Objectives",
    "Generate Risk Assessment and Mitigation Plan",
    "Outline Project Timeline and Phases"
  ],
  "assumptions": []
}"""

    # Task 2: Reflector request
    if "verify if all aspects" in prompt_lower or "reflector" in prompt_lower or "reflection" in prompt_lower:
        # Check if the generated sections contains Owner Responsibilities
        sections_part = ""
        if "generated so far:" in prompt_lower:
            temp = prompt_lower.split("generated so far:")[1]
            if "please review" in temp:
                sections_part = temp.split("please review")[0]
            else:
                sections_part = temp
            
        has_owner_section = "responsibilities" in sections_part or "owner" in sections_part
        
        if has_owner_section:
            return """{
  "is_complete": true,
  "missing_or_weak_sections": [],
  "notes": "All required sections present. No retries needed."
}"""
        
        # If it doesn't have it, and it's a Brief, it's incomplete
        if "brief" in prompt_lower:
            return """{
  "is_complete": false,
  "missing_or_weak_sections": ["Define Roles and Owner Responsibilities"],
  "notes": "The document lacks an Owner and Responsibilities assignment, which is critical for team alignment. Need to generate this section."
}"""
        return """{
  "is_complete": true,
  "missing_or_weak_sections": [],
  "notes": "All sections successfully compiled and verified."
}"""

    # Task 3: Section generation request (Executor)
    if "identify attendees" in prompt_lower:
        return """### Meeting Details
- **Date:** July 2, 2026
- **Time:** 10:00 AM - 11:30 AM EST
- **Facilitator:** Product Management Lead
- **Attendees:** 
  - Sarah Jenkins (Product Marketing Director)
  - David Chen (VP of Engineering)
  - Elena Rostova (Lead Architect)
  - Marcus Aurelius (UX Research Lead)
  - Jessica Vance (Brand Marketing Specialist)
"""
    elif "summarize agenda" in prompt_lower or "product roadmap" in prompt_lower:
        return """### Product Roadmap Discussion
The main agenda was to align the Engineering and Marketing groups on the upcoming release schedule for Q3-Q4 2026. 
David presented the engineering timelines, highlighting the technical challenges in migrating backend microservices.
Sarah raised concerns about marketing campaign alignment, stressing that campaigns require at least a 4-week frozen window prior to launch.
Key topics discussed:
1. Microservices migration timeline and code freeze dependencies.
2. Coordinate Beta release feedback loop.
3. Align marketing copy assets with finalized feature specs.
"""
    elif "key decisions" in prompt_lower:
        return """### Key Decisions Made
1. **Unified Launch Date:** The launch is scheduled for October 15, 2026. Code freeze will happen on September 15, 2026.
2. **Weekly Syncs:** Engineering and Marketing will hold weekly roadmap syncs on Thursdays at 2:00 PM EST.
3. **Beta Group Size:** Limit the initial Beta launch group to 500 customers to manage infrastructure load.
"""
    elif "action items" in prompt_lower or "next steps" in prompt_lower:
        return """### Action Items & Next Steps
| Action Item | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Finalize campaign launch budget | Sarah Jenkins | July 15, 2026 | In Progress |
| Setup Staging migration environment | Elena Rostova | July 20, 2026 | Pending |
| Design customer invitation email | Marcus Aurelius | July 10, 2026 | Planned |
| Create documentation draft for Beta | David Chen | July 30, 2026 | Planned |
"""
    elif "roles and owner" in prompt_lower:
        return """### Roles and Owner Responsibilities
| Team Member | Role | Primary Responsibility |
| :--- | :--- | :--- |
| David Chen | Technical Owner | Oversees backend microservice infrastructure and database migration stability. |
| Sarah Jenkins | Product/Marketing Owner | Responsible for go-to-market communication, feature documentation, and PR. |
| Elena Rostova | Infrastructure Lead | Responsible for setting up CI/CD pipelines, staging environments, and Kubernetes orchestration. |
"""
    elif "feature overview" in prompt_lower:
        return """### Feature Overview and Objectives
The new feature alignment brief centers around **Project Nexus Core Migration**. The main objective is to smoothly transition core user endpoints to a scalable microservices architecture without breaking legacy integrations.
- **Goal:** Improve API responsiveness by 40% and support auto-scaling up to 10x traffic spikes.
- **Target Audience:** Cross-functional Engineering, Product, and QA teams.
"""
    elif "key requirements" in prompt_lower:
        return """### Key Requirements and Use Cases
1. **Backward Compatibility:** All existing REST endpoints must respond with the identical JSON structure.
2. **Zero Downtime Migration:** Database writes must be synchronized via a double-write pattern during the switchover window.
3. **Robust Monitoring:** Implement Prometheus metrics and Grafana dashboard alerts for latency spikes.
"""
    elif "implementation phases" in prompt_lower or "timeline" in prompt_lower:
        return """### Implementation Phases and Timeline
- **Phase 1: Architecture Review & Design:** Completed by July 31, 2026.
- **Phase 2: Dual-Writing Pattern Deployment:** Completed by August 31, 2026.
- **Phase 3: Beta Migration (10% Traffic):** Completed by September 15, 2026.
- **Phase 4: Full Production Switch:** Completed by October 15, 2026.
"""
    elif "scope and objectives" in prompt_lower:
        return """### Project Scope and Objectives
This document establishes the plan for migrating the legacy monolithic backend to a distributed microservices framework. 
- **In Scope:** Payment gateway service, user authentication service, and product catalog service.
- **Out of Scope:** Legacy reporting engine and offline data warehousing.
- **Objective:** Lower operational overhead and reduce deployment times from 4 hours to 10 minutes.
"""
    elif "risk assessment" in prompt_lower:
        return """### Risk Assessment and Mitigation Plan
| Risk Description | Severity | Probability | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| Database synchronization lag during cutover | High | Medium | Implement dual-write sync checking script. |
| Team unfamiliarity with new deployment tools | Medium | High | Conduct 3 training workshops in July. |
| API Gateway latency overhead | Low | High | Enable Redis caching on the edge routers. |
"""
    else:
        # Generic section generator fallback
        return f"""### {prompt.split('heading')[-1].split('section')[-1].strip()[:60]}
This section was generated to cover the requested topic: {prompt[:120]}...
- Key point 1: Detail and analysis of the topic.
- Key point 2: Standard operational guidelines and best practices.
- Key point 3: Integration plan and timeline milestones.
"""


def call_gemini(prompt: str, json_mode: bool = False) -> str:
    """Calls Gemini API via the official SDK."""
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    import google.generativeai as genai
    model = genai.GenerativeModel(model_name)
    
    generation_config = {}
    if json_mode:
        generation_config["response_mime_type"] = "application/json"
        
    response = model.generate_content(
        prompt,
        generation_config=generation_config if json_mode else None
    )
    return response.text


def call_groq(prompt: str, json_mode: bool = False) -> str:
    """Calls Groq API via the OpenAI SDK wrapper."""
    model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    response = groq_client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"} if json_mode else None,
        temperature=0.2
    )
    return response.choices[0].message.content


def generate_text(prompt: str, json_mode: bool = False, max_retries: int = 1) -> str:
    """
    Main entry point for generating text using LLM with exponential backoff.
    Falls back to mock generator if API keys are missing or call fails after retries.
    """
    if PROVIDER == "mock":
        return mock_generate_text(prompt, json_mode)
        
    wait_time = 2.0  # Initial wait time for retry (seconds)
    
    for attempt in range(max_retries + 1):
        try:
            if PROVIDER == "gemini" and has_gemini:
                logger.info(f"Calling Gemini API (Attempt {attempt+1}/{max_retries+1})...")
                return call_gemini(prompt, json_mode)
            elif PROVIDER == "groq" and has_groq:
                logger.info(f"Calling Groq API (Attempt {attempt+1}/{max_retries+1})...")
                return call_groq(prompt, json_mode)
            else:
                raise ValueError(f"Selected provider '{PROVIDER}' is not configured.")
        except Exception as e:
            logger.error(f"Error calling {PROVIDER} on attempt {attempt+1}: {e}")
            if attempt < max_retries:
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                wait_time *= 2.0
            else:
                logger.warning(f"All retries failed. Falling back to Mock LLM.")
                return mock_generate_text(prompt, json_mode)
                
    return mock_generate_text(prompt, json_mode)
