import json
import requests
import time
import datetime

import numpy as np

def is_sub(mx, adj_mx):
    idx1 = np.where(mx == 1)
    idx2 = np.where(adj_mx == 1)
    result = all((index in zip(*idx2)) for index in zip(*idx1))
    return result

def get_calling_services(prometheus_url, start_time, end_time, service_name, namespace="default"):
    
    query_url = f"{prometheus_url}/api/v1/query_range"
    query = (
        f'sum(increase(istio_requests_total{{'
        f'destination_service_name="{service_name}", '
        f'destination_service_namespace="{namespace}"}}[30s]))'
        f'by (source_canonical_service)'
    )
    params = {
        "query": query,
        "start": start_time,
        "end": end_time,
        "step": "30s"
    }

    try:
        response = requests.get(query_url, params=params)
        response.raise_for_status()

        data = response.json()
        results = data.get("data", {}).get("result", [])
        
        calling_services = []
        for result in results:
            source_workload = result["metric"].get("source_canonical_service")
            if source_workload:
                calling_services.append(f"{source_workload}")

        return list(set(calling_services))
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from Prometheus: {e}")
        return []

def graph_fetch(config, Gateway, save_file, adj_mx, save):
    prometheus_host = config.get("prometheus_host")
    times = config.get("times")
    start_time = times[0]
    end_or_lasted = times[1]
    services = config.get("services")
    namespace = config.get("namespace")
    interval = config.get("interval")

    start_time = datetime.datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)
    if type(end_or_lasted) == str:
        end_time = datetime.datetime.strptime(end_or_lasted, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)#######因为时区问题要加8
        lasted_time = int((end_time-start_time).total_seconds())#有多少秒
    else:
        lasted_time = int(end_or_lasted)

    graphs = []
    zeros_n = 0
    for k in range(0, lasted_time, int(interval)):
        s = start_time + datetime.timedelta(seconds=k)
        s = s.replace(tzinfo=datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        e = start_time + datetime.timedelta(seconds=(k + 1))
        e = e.replace(tzinfo=datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        
        graph = np.zeros((len(services), len(services)))
        for service in services:
            i = services.index(service)
            callers = get_calling_services(prometheus_host, s, e, service, namespace)
            for caller in callers:
                if caller == Gateway or caller not in services:
                    continue
                j = services.index(caller)
                graph[i][j] = 1
                graph[j][i] = 1
        graphs.append(graph)
        if not adj_mx is None and not is_sub(graph, adj_mx):
            condition = (graph == 1) & (adj_mx != 1)
            graph[condition] = 0
            print("graph error!")
        if np.all(graph == 0):
            zeros_n += 1
            print("all zeros!")
    print(f"zeros: {zeros_n}")

    dynamic_graph = np.stack(graphs, axis=0)
    if save:
        np.savez(save_file, dynamic_graph)
    return dynamic_graph

def graph_fetch_(prometheus_host, Gateway, times, services, namespace, interval, save, save_file, adj_mx):
    start_time = times[0]
    end_or_lasted = times[1]
    start_time = datetime.datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)
    if type(end_or_lasted) == str:
        end_time = datetime.datetime.strptime(end_or_lasted, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)#######因为时区问题要加8
        lasted_time = int((end_time-start_time).total_seconds())#有多少秒
    else:
        lasted_time = int(end_or_lasted)

    graphs = []
    for k in range(0, lasted_time, int(interval)):
        s = start_time + datetime.timedelta(seconds=k)
        s = s.replace(tzinfo=datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        e = start_time + datetime.timedelta(seconds=(k + 1))
        e = e.replace(tzinfo=datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        
        graph = np.zeros((len(services), len(services)))
        for service in services:
            i = services.index(service)
            callers = get_calling_services(prometheus_host, s, e, service, namespace)
            for caller in callers:
                if caller == Gateway:
                    continue
                j = services.index(caller)
                graph[i][j] = 1
                graph[j][i] = 1
        graphs.append(graph)
        if not adj_mx is None and (not is_sub(graph, adj_mx) or np.all(graph == 0)):
            print("error")

    dynamic_graph = np.stack(graphs, axis=0)
    if save:
        np.savez(save_file, dynamic_graph)
    return dynamic_graph

if __name__ == "__main__":
    adj_mx_dir = "../dataset/adj_mx.npz"
    adj_mx = np.load(adj_mx_dir)['arr_0']
    with open("../config/metric_fetch_train.json", "r") as f:
        config = json.load(f)
    dynamic_graph = graph_fetch(config, "istio-ingressgateway", "../dataset/dynamic_graph.npz", adj_mx, True)
    print(dynamic_graph.shape)
