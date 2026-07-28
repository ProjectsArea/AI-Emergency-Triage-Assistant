# services/triage_agent.py
# Agentic triage service using LangChain PromptTemplate + Ollama Cloud Client.
# Flow: collect symptoms -> format prompt -> reason with cloud LLM -> parse JSON.

import json
import re

from langchain_core.prompts import PromptTemplate
from ollama import Client

from config import Config


# Prompt that instructs the LLM to act as an emergency triage agent
# and return a strict JSON object for reliable parsing.
TRIAGE_PROMPT = PromptTemplate(
    input_variables=[
        "patient_name",
        "age",
        "gender",
        "symptoms",
        "duration",
        "diseases",
        "medications",
    ],
    template="""
You are an AI Emergency Triage Assistant — an agentic AI that reasons about
patient symptoms, decides severity, and recommends the next action.

IMPORTANT: This is decision support only, not a medical diagnosis.
Always recommend seeking professional medical care when unsure.

Patient information:
- Name: {patient_name}
- Age: {age}
- Gender: {gender}
- Symptoms: {symptoms}
- Duration: {duration}
- Existing diseases: {diseases}
- Current medications: {medications}

Your agent workflow:
1. Analyze the symptoms carefully.
2. Consider age, duration, existing diseases, and medications.
3. Decide the emergency severity level.
4. Infer a probable condition (high-level, not a formal diagnosis).
5. Suggest immediate actions and a clear recommendation.
6. Assign a confidence score between 0 and 100.

Severity must be exactly one of: Critical, High, Medium, Low

Recommendation should be one primary action such as:
- Call ambulance
- Go to ER
- Visit doctor today
- Monitor symptoms
- Take rest

Respond with ONLY valid JSON (no markdown, no extra text) in this exact shape:
{{
  "condition": "",
  "severity": "",
  "recommendation": "",
  "confidence": "",
  "reasoning": ""
}}
""",
)


def _get_ollama_client():
    """
    Official Ollama Cloud client (same pattern as Ollama docs):

        Client(
            host="https://ollama.com",
            headers={'Authorization': 'Bearer ' + api_key}
        )
    """
    api_key = Config.OLLAMA_API_KEY
    if not api_key:
        raise ValueError(
            "OLLAMA_API_KEY is not set. Add it to your environment or a .env file."
        )

    # timeout prevents the assessment page from spinning forever
    return Client(
        host=Config.OLLAMA_BASE_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=120.0,
    )


def _call_cloud_llm(prompt_text):
    """
    Send the formatted LangChain prompt to Ollama Cloud and return assistant text.
    Uses non-streaming chat so Flask gets one complete response.
    """
    client = _get_ollama_client()
    response = client.chat(
        model=Config.OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt_text}],
        stream=False,
    )

    # ollama-python may return a dict or an object depending on version
    if isinstance(response, dict):
        message = response.get("message") or {}
        content = message.get("content") or ""
        thinking = message.get("thinking") or ""
    else:
        message = getattr(response, "message", None)
        content = getattr(message, "content", "") if message else ""
        thinking = getattr(message, "thinking", "") if message else ""

    text = (content or "").strip()
    # Some reasoning models put useful text in "thinking" if content is empty
    if not text and thinking:
        text = str(thinking).strip()

    if not text:
        raise ValueError("Empty response from Ollama Cloud")

    return text


def _extract_json(text):
    """
    Extract a JSON object from the LLM response.
    Handles cases where the model wraps JSON in markdown code fences.
    """
    if not text:
        raise ValueError("Empty LLM response")

    cleaned = text.strip()

    # Remove ```json ... ``` fences if present
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    # Find the outermost JSON object if extra text remains
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in LLM response")

    return json.loads(cleaned[start : end + 1])


def _normalize_result(data):
    """Validate and normalize severity / confidence fields."""
    severity = str(data.get("severity", "Medium")).strip().title()
    allowed = {"Critical", "High", "Medium", "Low"}
    if severity not in allowed:
        lower = severity.lower()
        if "critic" in lower or "emerg" in lower:
            severity = "Critical"
        elif "high" in lower or "urgent" in lower:
            severity = "High"
        elif "low" in lower or "mild" in lower:
            severity = "Low"
        else:
            severity = "Medium"

    confidence = str(data.get("confidence", "50")).strip().replace("%", "")
    try:
        conf_num = max(0, min(100, float(confidence)))
        confidence = f"{int(conf_num)}%"
    except ValueError:
        confidence = "50%"

    return {
        "condition": str(data.get("condition", "Undetermined")).strip() or "Undetermined",
        "severity": severity,
        "recommendation": str(data.get("recommendation", "Visit doctor today")).strip()
        or "Visit doctor today",
        "confidence": confidence,
        "reasoning": str(data.get("reasoning", "No reasoning provided.")).strip()
        or "No reasoning provided.",
    }


def _fallback_result(error_message):
    """Safe fallback when Ollama Cloud fails — page still completes."""
    return {
        "condition": "Unable to assess (AI offline)",
        "severity": "Medium",
        "recommendation": "Visit doctor today",
        "confidence": "0%",
        "reasoning": (
            "The triage agent could not complete LLM analysis. "
            f"Details: {error_message}. "
            "Check OLLAMA_API_KEY and OLLAMA_MODEL in your .env file. "
            "Seek professional medical care if symptoms worsen."
        ),
    }


def run_triage_agent(patient_data):
    """
    Agentic triage entry point.

    Steps:
      1. Format patient data with LangChain PromptTemplate
      2. Call Ollama Cloud via official Client
      3. Parse JSON and normalize fields

    Returns:
        dict: condition, severity, recommendation, confidence, reasoning
    """
    try:
        # Step: build prompt with LangChain PromptTemplate
        prompt_text = TRIAGE_PROMPT.format(
            patient_name=patient_data.get("patient_name", ""),
            age=patient_data.get("age", ""),
            gender=patient_data.get("gender", ""),
            symptoms=patient_data.get("symptoms", ""),
            duration=patient_data.get("duration", "Not specified"),
            diseases=patient_data.get("diseases", "None"),
            medications=patient_data.get("medications", "None"),
        )

        # Step: reason with Ollama Cloud
        raw_response = _call_cloud_llm(prompt_text)

        # Step: parse structured agent output
        parsed = _extract_json(raw_response)
        return _normalize_result(parsed)

    except Exception as exc:
        return _fallback_result(str(exc))
