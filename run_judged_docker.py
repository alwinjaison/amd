import os
import subprocess
from pathlib import Path

def load_dotenv(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            env[key.strip()] = value.strip()
    return env

def main():
    repo_root = Path(r"c:\Users\Alwin Jaison\Desktop\hack\Token_Optmization")
    env_path = repo_root / ".env"
    env_vars = load_dotenv(env_path)
    
    # Supply defaults for missing variables
    if not env_vars.get("FIREWORKS_BASE_URL"):
        env_vars["FIREWORKS_BASE_URL"] = "https://api.fireworks.ai/inference/v1"
    if not env_vars.get("ALLOWED_MODELS"):
        env_vars["ALLOWED_MODELS"] = "accounts/fireworks/models/glm-5p2,accounts/fireworks/models/kimi-k2p7-code,accounts/fireworks/models/gpt-oss-120b,accounts/fireworks/models/minimax-m3"
        
    docker_env = []
    for k, v in env_vars.items():
        docker_env.extend(["-e", f"{k}={v}"])
    
    # Enable local model for factual, ner, and sentiment categories (lightweight short-answer tasks)
    docker_env.extend(["-e", "LOCAL_CATEGORIES=factual,ner,sentiment"])
    docker_env.extend(["-e", "LOCAL_VERIFIED_CATEGORIES="])
    docker_env.extend(["-e", "LOCAL_THREADS=2"])
    
    input_mount = f"{repo_root}/input:/input:ro"
    output_mount = f"{repo_root}/output:/output"
    models_mount = f"{repo_root}/models:/models:ro"
    
    cmd = [
        "docker", "run", "--rm",
        "--cpus=2", "--memory=4g",
        "-v", input_mount,
        "-v", output_mount,
        "-v", models_mount,
    ] + docker_env + ["token-optimization:latest"]
    
    print("Running docker command...")
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    stdout, stderr = process.communicate()
    
    # Redact API key if it leaks in stdout/stderr
    api_key = env_vars.get("FIREWORKS_API_KEY")
    if api_key:
        stdout = stdout.replace(api_key, "[REDACTED]")
        stderr = stderr.replace(api_key, "[REDACTED]")
        
    print("\n--- DOCKER CONTAINER STDOUT ---")
    print(stdout)
    print("\n--- DOCKER CONTAINER STDERR ---")
    print(stderr)
    
if __name__ == "__main__":
    main()
