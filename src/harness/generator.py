from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage

from harness.config import GENERATOR_MODEL, GENERATOR_SYSTEM_PROMPT


async def generate_site(
    prompt: str, workspace_dir: str, iteration: int
) -> None:
    """Use the Claude Agent SDK to generate a static website.

    The agent's cwd is set to workspace_dir so it can:
    - Read config.json for the original request
    - Read feedback/iteration-{N}.json for prior evaluator feedback
    - Write website files to app/
    """
    if iteration == 1:
        composed_prompt = (
            f"{prompt}\n\n"
            f"This is iteration 1. Read config.json to confirm the requirements, "
            f"then create the website files in the app/ directory."
        )
    else:
        composed_prompt = (
            f"Original request: {prompt}\n\n"
            f"This is iteration {iteration}. The evaluator rejected the previous attempt.\n"
            f"1. Read the feedback file at feedback/iteration-{iteration - 1}.json\n"
            f"2. Understand every issue the evaluator raised\n"
            f"3. Regenerate the website in app/, addressing ALL feedback\n"
            f"4. Focus especially on the dimensions that scored lowest"
        )

    options = ClaudeAgentOptions(
        model=GENERATOR_MODEL,
        allowed_tools=["Write", "Read", "Glob"],
        permission_mode="bypassPermissions",
        system_prompt=GENERATOR_SYSTEM_PROMPT,
        cwd=workspace_dir,
        max_turns=30,
    )

    async for message in query(prompt=composed_prompt, options=options):
        if isinstance(message, ResultMessage):
            print(f"  Generator finished (cost: ${message.total_cost_usd:.4f})")
