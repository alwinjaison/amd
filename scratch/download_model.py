import os
import sys
import urllib.request
import time

URL = "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf"
OUTPUT_DIR = "models"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "qwen2.5-3b-instruct-q4_k_m.gguf")

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"Downloading Qwen2.5-3B-Instruct GGUF from: {URL}")
    print(f"Saving to: {OUTPUT_PATH}")
    
    start_time = time.time()
    last_report = start_time
    
    def report_hook(block_num, block_size, total_size):
        nonlocal last_report
        current_time = time.time()
        if current_time - last_report < 5.0:  # print progress every 5 seconds
            return
        last_report = current_time
        
        downloaded = block_num * block_size
        percentage = (downloaded / total_size) * 100 if total_size > 0 else 0
        speed = downloaded / (current_time - start_time) / (1024 * 1024)  # MB/s
        print(f"Downloaded: {downloaded / (1024 * 1024):.1f} MB / {total_size / (1024 * 1024):.1f} MB ({percentage:.1f}%) | Speed: {speed:.2f} MB/s")
        sys.stdout.flush()

    try:
        # Download
        urllib.request.urlretrieve(URL, OUTPUT_PATH, reporthook=report_hook)
        print("Download completed successfully!")
        
        # Verify file size
        actual_size = os.path.getsize(OUTPUT_PATH)
        print(f"Verified file size: {actual_size / (1024*1024*1024):.2f} GB")
        
    except Exception as e:
        print(f"Download failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
