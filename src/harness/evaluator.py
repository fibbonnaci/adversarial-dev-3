import base64
import json

import anthropic

from harness.config import EVALUATOR_MODEL, EVALUATOR_SYSTEM_PROMPT
from harness.models import EvaluationResult


async def evaluate_site(
    code_files: dict[str, str],
    screenshot_path: str,
    original_prompt: str,
) -> EvaluationResult:
    """Evaluate generated website using code review + screenshot vision analysis."""
    with open(screenshot_path, "rb") as f:
        screenshot_b64 = base64.b64encode(f.read()).decode()

    # Build content blocks: original prompt, code files, screenshot
    content: list[dict] = [
        {"type": "text", "text": f"## Original Request\n{original_prompt}"},
    ]
    for filename, code in code_files.items():
        content.append(
            {"type": "text", "text": f"## {filename}\n```\n{code}\n```"}
        )
    content.append(
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": screenshot_b64,
            },
        }
    )
    content.append(
        {
            "type": "text",
            "text": (
                "Evaluate this website against the rubric. Be critical.\n\n"
                "Respond with ONLY valid JSON matching this exact schema:\n"
                "{\n"
                '  "design_quality": {"score": <1-10>, "reasoning": "<str>", "suggestions": ["<str>"]},\n'
                '  "originality": {"score": <1-10>, "reasoning": "<str>", "suggestions": ["<str>"]},\n'
                '  "craft": {"score": <1-10>, "reasoning": "<str>", "suggestions": ["<str>"]},\n'
                '  "functionality": {"score": <1-10>, "reasoning": "<str>", "suggestions": ["<str>"]},\n'
                '  "overall_feedback": "<str>"\n'
                "}\n"
                "No markdown fences, no explanation — just the JSON object."
            ),
        }
    )

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=EVALUATOR_MODEL,
        max_tokens=8000,
        system=EVALUATOR_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )

    # Extract JSON from response
    for block in response.content:
        if block.type == "text":
            result_json = json.loads(block.text)
            return EvaluationResult(**result_json)

    raise RuntimeError("Evaluator returned no text response")
