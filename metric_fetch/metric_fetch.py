#coding=utf-8
import urllib.parse
import requests
import os
import datetime
import time
import json
import pandas as pd
import numpy as np

template = {
    "vCPU": "sum(rate(container_cpu_usage_seconds_total{{namespace='{0}',container='{1}'}}[{2}]))",
    "cpu":"sum(irate(container_cpu_usage_seconds_total{{container='{1}',namespace='{0}'}}[{2}]))/sum(container_spec_cpu_quota{{container='{1}',namespace=~'{0}'}}/container_spec_cpu_period{{container='{1}',namespace='{0}'}})",
    "mem": "sum(container_memory_usage_bytes{{namespace='{0}',container='{1}'}}) / sum(container_spec_memory_limit_bytes{{namespace='{0}',container='{1}'}})",
    "mem_": "sum(container_memory_usage_bytes{{namespace='{0}',container='{1}'}})",
    "res": "sum(rate(istio_request_duration_milliseconds_sum{{reporter='destination',destination_service_namespace='{0}',destination_service_name='{1}'}}[{2}]))/sum(rate(istio_request_duration_milliseconds_count{{reporter='destination',destination_service_namespace='{0}',destination_service_name='{1}'}}[{2}]))/1000",
    "req": "sum(rate(istio_requests_total{{destination_service_namespace='{0}',destination_service_name='{1}'}}[{2}]))",
    "rec": "sum(rate(istio_tcp_received_bytes_total{{destination_service_namespace='{0}',destination_service_name='{1}'}}[{2}]))",
    "pod": "count(container_spec_cpu_period{{namespace='{0}',container='{1}'}})"
}
# metrics = ['cpu', 'res', 'req', 'pod', 'mem']

def save_fetch_data(prometheus_url, svc_name, namespace, mode, start_time, latsted_time, interval, save_file):
    api_str = template[mode].format(namespace, svc_name, str(interval)+'s')#mode为pod，
    # start_time = datetime.datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
    with open(save_file, 'w') as f:
        for i in range(0, latsted_time, int(interval)):#以interval为间隔
            t = start_time + datetime.timedelta(seconds=i)#加时间
            unixtime = time.mktime(t.timetuple())#返回用秒数来表示时间的浮点数。
            url = prometheus_url + api_str + "&time=" + str(unixtime)
            res = requests.get(url).json()["data"]
            if "result" in res and len(res["result"]) > 0 and "value" in res["result"][0]:
                v = res["result"][0]["value"]
                if v[1] == 'NaN':
                    print("0", file=f)
                else:
                    print(str(v[1]), file=f)
            else:
                print("0", file=f)


def save_all_fetch_data(prometheus_url, times, root_dir, interval, namespace, services, metrics):
    if not os.path.exists(root_dir):#若不存在则创建一个
        os.makedirs(root_dir)
    start_time = times[0]
    end_or_lasted = times[1]
    start_time = datetime.datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)
    if type(end_or_lasted) == str:
        end_time = datetime.datetime.strptime(end_or_lasted, '%Y-%m-%d %H:%M:%S') #+ datetime.timedelta(hours=8)#######因为时区问题要加8
        lasted_time = int((end_time-start_time).total_seconds())#有多少秒
    else:
        lasted_time = int(end_or_lasted)
    if os.path.exists(root_dir+'{}_productpage_res.log'.format(interval)):
        print("Iternum needs update")
        return
    for svc in services:
        for m in metrics:
            save_fetch_data(prometheus_url, svc, namespace, m, start_time, lasted_time, interval, root_dir+"{}_{}_{}.log".format(interval, svc, m))
            # print("saved file:"+root_dir+"{}_{}_{}.log".format(interval, svc, m))

if __name__ == '__main__':
    with open("../config/metric_fetch_train.json", "r") as f:
        config = json.load(f)

    prometheus_url = config.get("base_url")
    namespace = config.get("namespace")
    interval = config.get("interval")
    services = config.get("services")
    save_dir = config.get("save_dir")
    times = config.get("times")
    metrics = config.get("metrics")
    print(times)
    print(save_dir)
    save_all_fetch_data(prometheus_url, times, root_dir=save_dir, interval=interval, namespace=namespace, services=services, metrics=metrics)
