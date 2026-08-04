import json
import numpy as np

def evaluate_avg(services, metric, save_dir, interval):
    result = {}
    for service in services:
        file = save_dir + "{}_{}_{}.log".format(interval, service, metric)
        vals = np.genfromtxt(file, dtype=np.double)
        avg = np.mean(vals)
        result[service] = avg
    avg_all = np.mean(list(result.values()))
    return result, avg_all

with open("./config/metric_fetch_train.json", "r") as f:
    config = json.load(f)

services = config.get("services")
save_dir = config.get("save_dir")
interval = config.get("interval")
print(save_dir)

metric = "res"
res_result, res_avg_all = evaluate_avg(services, metric, save_dir, interval)

metric = "pod"
pod_result, pod_avg_all = evaluate_avg(services, metric, save_dir, interval)

print(f"cpu cost: {pod_avg_all} res time: {res_avg_all} sla violate: ")