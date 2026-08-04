import time
import json
import numpy as np

from RIDs import RIDMiner

def main():
    with open("./config/metric_fetch_train.json", "r") as f:
        config = json.load(f)
    namespace = config.get("namespace", "default")
    # services = config.get("istio_services", [])
    services = config.get("services", [])
    ridMiner = RIDMiner()

    result = []
    total_seconds = 5 * 3600
    interval = 30
    cycles = int(total_seconds // interval)
    for _ in range(cycles):
        cycle_start = time.time()
        
        rid = ridMiner.get_rid(namespace, services)
        result.append(rid)

        elapsed = time.time() - cycle_start
        wait_time = interval - elapsed
        
        if wait_time > 0:
            time.sleep(wait_time)

    result_rid = np.stack(result, axis=0)
    save_path = "./dataset/rid.npz"
    np.savez(save_path, result_rid)
    print(result_rid.shape)