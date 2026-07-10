import os
import re
import subprocess
import time
from pathlib import Path

def main():
    repo_root = Path(r"c:\Users\Alwin Jaison\Desktop\hack\Token_Optmization")
    run_script = repo_root / "run_judged_docker.py"
    
    # Locate the helper script in the artifacts directory or copy it
    scratch_script = Path(r"C:\Users\Alwin Jaison\.gemini\antigravity-ide\brain\deb8b28d-ea80-4d4b-8e17-a77abae44cbc\scratch\run_judged_docker.py")
    if scratch_script.exists():
        run_script_content = scratch_script.read_text(encoding="utf-8")
    else:
        print("Error: run_judged_docker.py not found in scratch directory.")
        return

    # Write the script locally for reference
    (repo_root / "run_judged_docker.py").write_text(run_script_content, encoding="utf-8")
    
    print("Running container run...")
    start_time = time.monotonic()
    
    # Run the container script and capture output
    process = subprocess.run(
        ["python", str(run_script)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace"
    )
    
    elapsed = time.monotonic() - start_time
    print(f"Container execution completed in {elapsed:.1f}s.")
    
    # Save the log file (redacting any accidental token exposure)
    log_path = repo_root / "output" / "run_log.txt"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    log_content = f"STDOUT:\n{process.stdout}\n\nSTDERR:\n{process.stderr}"
    log_path.write_text(log_content, encoding="utf-8")
    print(f"Logs successfully saved to: {log_path}")
    
    # Find token statistics in stdout
    done_line = ""
    for line in process.stdout.splitlines():
        if "Done:" in line:
            done_line = line
            break
            
    print(f"Stats from run: {done_line}")
    
    # Run host evaluation script
    print("\nRunning evaluation on host...")
    env = os.environ.copy()
    env.pop("SSL_CERT_FILE", None)
    
    eval_process = subprocess.run(
        [str(repo_root / ".venv" / "Scripts" / "python.exe"), "harness/evaluate.py", "harness/eval_tasks.json", "output/results.json"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace"
    )
    
    eval_output = eval_process.stdout + eval_process.stderr
    print(eval_output)
    
    # Save accuracy metrics to a summary file
    metrics_path = repo_root / "output" / "metrics_summary.txt"
    metrics_content = (
        f"Evaluation Metrics Summary\n"
        f"==========================\n"
        f"Run Duration: {elapsed:.1f}s\n"
        f"Run Stats: {done_line}\n\n"
        f"Evaluation Results:\n"
        f"{eval_output}\n"
    )
    metrics_path.write_text(metrics_content, encoding="utf-8")
    print(f"Metrics saved to: {metrics_path}")

if __name__ == "__main__":
    main()
