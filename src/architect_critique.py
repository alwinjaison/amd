import os
import sys
from openai import OpenAI

def _load_local_env(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))

_load_local_env()

FILES_TO_CRITIQUE = [
    "src/router.py",
    "src/answer.py",
    "src/solvers.py",
    "src/config.py",
    "src/main.py",
]

def main():
    api_key = os.environ.get("FIREWORKS_API_KEY")
    base_url = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")
    
    if not api_key:
        print("Error: FIREWORKS_API_KEY not found in environment.", file=sys.stderr)
        sys.exit(1)
        
    # Read files
    codebase = []
    for filepath in FILES_TO_CRITIQUE:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                codebase.append(f"=== FILE: {filepath} ===\n{f.read()}\n")
        else:
            print(f"Warning: File {filepath} not found.", file=sys.stderr)
            
    code_text = "\n".join(codebase)
    
    # Prompt construction
    prompt = f"""You are a SOTA AI Systems Architect and LLM Inference Optimization Expert.
Your task is to analyze, challenge, and critique the following codebase built for the AMD Developer Hackathon Track 1.

Objective:
"Solve every user request using the minimum number of tokens possible while maintaining at least 84% accuracy."

Critique targets:
1. **Over-engineering**: Identify unnecessary abstractions, redundant logic, or library dependency overhead.
2. **Brittle Heuristics**: Are the regex routing patterns in `router.py` vulnerable to adversarial phrasings in unseen hidden test sets?
3. **Local/Remote Fallback Vulnerabilities**: Are there concurrency, race-condition, or budget-exhaustion risks in `main.py` and `local.py`?
4. **Token Leaks**: Are we sending unnecessary system instructions, palliatives, or reasoning budgets?
5. **Correctness Gaps**: Check the programmatic math and logic solvers in `solvers.py` for logical bugs or edge-case failures.

Be brutally honest, precise, and practical. Provide concrete recommendations.

Codebase:
{code_text}
"""

    client = OpenAI(api_key=api_key, base_url=base_url)
    
    # Use minimax-m3 or glm-5p2 (high-capacity reasoning models)
    model = "accounts/fireworks/models/glm-5p2"
    
    print(f"Sending codebase to {model} for critique...")
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a critical, expert AI Systems Architect. Output your critique directly in markdown format."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=2040,
        )
        critique = response.choices[0].message.content.strip()
        
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        report_path = os.path.join(output_dir, "critique_report.md")
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(critique)
            
        print("=" * 60)
        print(f"Architecture Critique Report successfully saved to: {report_path}")
        print("=" * 60)
        print(critique[:1200] + "\n... (truncated display)")
        print("=" * 60)
        
    except Exception as e:
        print(f"Critique failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
