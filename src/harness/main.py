import asyncio
import os
import sys

from dotenv import load_dotenv

load_dotenv()

from harness.config import (
    EVALUATOR_MODEL,
    GENERATOR_MODEL,
    MAX_ITERATIONS,
    SCORE_THRESHOLD,
    SCREENSHOT_HEIGHT,
    SCREENSHOT_WIDTH,
    SERVER_PORT,
    WORKSPACE_DIR,
)
from harness.evaluator import evaluate_site
from harness.generator import generate_site
from harness.models import HarnessConfig, HarnessProgress
from harness.screenshot import capture_screenshot
from harness.server import serve_directory
from harness.workspace import (
    get_app_dir,
    get_screenshot_path,
    init_workspace,
    read_app_files,
    write_config,
    write_feedback,
    write_progress,
)


async def run_harness(prompt: str, max_iterations: int = MAX_ITERATIONS) -> None:
    workspace = os.path.abspath(WORKSPACE_DIR)

    print("=== Website Generation Harness ===")
    print(f"Prompt: {prompt}")
    print(f"Max iterations: {max_iterations}, threshold: {SCORE_THRESHOLD}/10")
    print(f"Workspace: {workspace}\n")

    # --- Initialize workspace ---
    init_workspace(workspace)

    config = HarnessConfig(
        user_prompt=prompt,
        max_iterations=max_iterations,
        pass_threshold=SCORE_THRESHOLD,
        generator_model=GENERATOR_MODEL,
        evaluator_model=EVALUATOR_MODEL,
    )
    write_config(workspace, config)

    for iteration in range(1, max_iterations + 1):
        # --- Update progress ---
        write_progress(
            workspace,
            HarnessProgress(
                status="generating",
                current_iteration=iteration,
                max_iterations=max_iterations,
                completed_iterations=iteration - 1,
            ),
        )

        # --- Generate ---
        print(f"--- Iteration {iteration}/{max_iterations} ---")
        print(f"  Generating website...")
        await generate_site(prompt, workspace, iteration)

        # --- Read generated files ---
        code_files = read_app_files(workspace)
        if not code_files:
            print("  ERROR: Generator produced no HTML/CSS/JS files. Retrying...")
            write_feedback(workspace, iteration, _empty_feedback(
                "Generator produced no files. You MUST create app/index.html, app/style.css, and app/script.js."
            ))
            continue

        print(f"  Generated files: {', '.join(sorted(code_files.keys()))}")

        # --- Update progress ---
        write_progress(
            workspace,
            HarnessProgress(
                status="evaluating",
                current_iteration=iteration,
                max_iterations=max_iterations,
                completed_iterations=iteration - 1,
            ),
        )

        # --- Serve, screenshot, and publish link ---
        screenshot_path = get_screenshot_path(workspace, iteration)
        app_dir = get_app_dir(workspace)

        # Stop previous server if running
        if hasattr(run_harness, "_server_ctx"):
            run_harness._server_ctx.__exit__(None, None, None)

        server_ctx = serve_directory(app_dir, SERVER_PORT)
        site_url = server_ctx.__enter__()
        run_harness._server_ctx = server_ctx

        print(f"  Capturing screenshot from {site_url}...")
        await capture_screenshot(
            site_url, screenshot_path, SCREENSHOT_WIDTH, SCREENSHOT_HEIGHT
        )

        print(f"\n  Website live at: {site_url}")
        print(f"  Local file: file://{app_dir}/index.html\n")

        # --- Evaluate ---
        print("  Evaluating...")
        evaluation = await evaluate_site(code_files, screenshot_path, prompt)

        # --- Persist feedback ---
        write_feedback(workspace, iteration, evaluation)

        print(f"\n  Scores:")
        print(evaluation.summary())
        passes = evaluation.passes_threshold(SCORE_THRESHOLD)
        print(f"  Passes threshold: {'YES' if passes else 'NO'}\n")

        if passes:
            write_progress(
                workspace,
                HarnessProgress(
                    status="passed",
                    current_iteration=iteration,
                    max_iterations=max_iterations,
                    completed_iterations=iteration,
                ),
            )
            print(f"=== SUCCESS on iteration {iteration} ===")
            print(f"Final website: {site_url}")
            print(f"Local file: file://{app_dir}/index.html")
            print(f"(Server still running — press Ctrl+C to stop)")
            return

        print(f"  Feedback for next iteration:")
        print(f"  {evaluation.overall_feedback}\n")

    # --- Max iterations reached ---
    write_progress(
        workspace,
        HarnessProgress(
            status="max_iterations_reached",
            current_iteration=max_iterations,
            max_iterations=max_iterations,
            completed_iterations=max_iterations,
        ),
    )
    print(f"=== Reached max iterations ({max_iterations}) ===")
    print(f"Final website: {site_url}")
    print(f"Local file: file://{get_app_dir(workspace)}/index.html")
    print(f"All feedback stored in: {workspace}/feedback/")
    print(f"(Server still running — press Ctrl+C to stop)")


def _empty_feedback(message: str):
    """Create a minimal EvaluationResult for error cases."""
    from harness.models import DimensionScore, EvaluationResult

    dim = DimensionScore(score=1, reasoning=message, suggestions=[message])
    return EvaluationResult(
        design_quality=dim,
        originality=dim,
        craft=dim,
        functionality=dim,
        overall_feedback=message,
    )


def cli() -> None:
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = input("Enter website prompt: ")
    asyncio.run(run_harness(prompt))


if __name__ == "__main__":
    cli()
