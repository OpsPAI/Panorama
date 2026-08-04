from datetime import datetime, timedelta
import time
import json
import math
import numpy as np
import torch

from metric_fetch.metric_fetch import save_all_fetch_data
from metric_fetch.dynamic_graph_fetch import graph_fetch
from dependencies_extract.RID.RIDs import RIDMiner
from dataset.data_process import data_process
from utils.lape import _cal_lape_batch
from dataset.Panorama_dataset import PanoramaDataset
from model.Panorama import Panorama
from k8sop import K8sOP

with open("./config/autoscaling.json", "r") as f:
    config = json.load(f)

prometheus_url = config.get("prometheus_host") + "/api/v1/query?query="
past = config.get("past")
interval = config.get("interval")
save_dir = config.get("save_dir")
namespace = config.get("namespace")
services = config.get("services")
metrics = config.get("metrics")
data_dir = config.get("data_dir")
adj_mx_dir = config.get("adj_mx")
lape_dim = config.get("lape_dim")
checkpoint = config.get("checkpoint")
scale = config.get("scale")
max_pod = config.get("max_pod")
min_pod = config.get("min_pod")
scale_interval = config.get("scale_interval")

with open("./config/model.json", "r") as f:
    model_config = json.load(f)
with open("./config/dataset_config.json", "r") as f:
    dataset_config = json.load(f)

k8sOP = K8sOP()

ridMiner = RIDMiner()
dataset = PanoramaDataset(dataset_config)
input_dim = dataset_config.get("input_dim")

model = Panorama(model_config, dataset.get_data_feature())
model.load_state_dict(torch.load(checkpoint, map_location=torch.device('cpu'))[0])
model.eval()

while True:
    start = time.time()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    start_time = (datetime.now() - timedelta(seconds=past)).strftime("%Y-%m-%d %H:%M:%S")
    times = [start_time, current_time]
    config["times"] = times
    save_all_fetch_data(prometheus_url, times, root_dir=save_dir, interval=interval, services=services, namespace=namespace, metrics=metrics)
    dynamic_graph = graph_fetch(config, "istio-ingressgateway", "./dataset/data/mx/autoscaling.npz", dataset.get_data_feature().get("adj_mx"), False)
    dynamic_graph = torch.from_numpy(dynamic_graph).unsqueeze(0)
    rid = ridMiner.get_rid(namespace, services)
    ebd = dataset.get_data_feature().get("ebd_mx")[0]
    data_result = data_process(save_dir, data_dir, interval, services, metrics, save=False)
    datascaler = dataset._get_scalar(dataset.scaler_type, data_result[..., :input_dim], data_result[..., :input_dim])

    data = datascaler.transform(data_result[..., :input_dim])
    data = torch.from_numpy(data)
    data = data.unsqueeze(0)

    # adj_mx = np.load(adj_mx_dir)['arr_0']
    # lape_mx = _cal_lape(adj_mx, lape_dim)
    lape_mx = _cal_lape_batch(dynamic_graph, lape_dim)
    
    with torch.no_grad():
        pre = model(data, lape_mx, ebd, rid)
    pre = pre.squeeze(0).numpy()
    result = datascaler.inverse_transform(pre)

    services_num = len(services)
    
    print("---" * 20)
    print(times)
    s1 = "service"
    s2 = "pod"
    print(f"{s1.ljust(30)}{s2.rjust(30)}")
    print("---" * 20)
    if scale == "cpu":
        cpu_index = metrics.index("cpu")
        pod_index = metrics.index("pod")
        for i in range(services_num):
            pre_cpu = np.mean(data_result[:, i, cpu_index])
            pre_pod = np.mean(data_result[:, i, pod_index])
            service_cpu = np.mean(result[:, i, 0])
            service_pod = pre_pod * service_cpu / pre_cpu
            if service_pod == np.inf:
                service_pod = max_pod
                print(f"inf: {services[i]}")
            service_pod = math.ceil(float(service_pod))
            if service_pod > max_pod:
                service_pod = max_pod
            if service_pod < min_pod:
                service_pod = min_pod
            print(f"service: {services[i]} pre_cpu: {pre_cpu}  pod: {service_pod}")
            # k8sOP.scale_deployment_by_replicas(services[i], namespace, service_pod)
    elif scale == "pod":
        for i in range(services_num):
            service_pod = np.mean(result[:, i, 0])
            if math.isnan(service_pod):
                service_pod = 1
            service_pod = math.ceil(float(service_pod))
            print(f"{services[i].ljust(30)}{str(service_pod).rjust(30)}")
            if service_pod > max_pod:
                service_pod = max_pod
            if service_pod < min_pod:
                service_pod = min_pod
            k8sOP.scale_deployment_by_replicas(services[i], namespace, service_pod)
    else:
        raise NotImplementedError("scale way not implemented")

    end = time.time()
    tmp = end - start
    if tmp < scale_interval:
        time.sleep(scale_interval - tmp)
        print(f"scaling consumed {tmp} seconds!   waited {scale_interval - tmp} seconds!")
