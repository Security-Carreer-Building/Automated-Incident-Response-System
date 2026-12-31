import time
import urllib.request


while True:
    try:
        urllib.request.urlopen("http://api:8080/health", timeout=2).read()
        print("worker heartbeat", flush=True)
    except Exception as exc:
        print(f"worker could not reach API: {exc}", flush=True)
    time.sleep(5)
