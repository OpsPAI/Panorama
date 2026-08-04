import requests
import json
import time

class Client:
    def __init__(self, base_url):
        self.base_url = base_url

    def single_request(self, api):
        method = api.get("method")
        url = self.base_url + api.get("api")
        if method == "GET":
            res = requests.get(url, headers=api.get("headers"))
        elif method == "POST":
            res = requests.post(url, headers=api.get("headers"), json=api.get("json"), data=api.get("data"), cookies=api.get("cookies"), verify=api.get("verify"))
        elif method == "PUT":
            res = requests.put(url, headers=api.get("headers"), json=api.get("json"))
        elif method == "DELETE":
            # to do
            pass
        else:
            print(method, "request method not implemented")
        print("RESPONSE: ", res, res.text)
        return res

class TraceReq:
    def __init__(self, jaeger_url, service_filter):
        self.base_url = jaeger_url
        self.service_filter = service_filter

    def getTrace(self, service, start):
        api = "/api/traces?service=" + service + "&start=" + start
        url = self.base_url + api
        res = requests.get(url)
        traces = res.json().get("data")
        return traces

    # filter out microservices, modified as needed
    # def service_filter(self, service):
    #     return service.startswith("ts")
        # return service.endswith("default")

    def getAllTrace(self, start):
        get_services_api = "/api/services"
        url = self.base_url + get_services_api
        res = requests.get(url)
        services = res.json().get("data")
        filtered_services = list(filter(self.service_filter, services))
        allTraces = []
        for service in filtered_services:
            traces = self.getTrace(service, start)
            allTraces = allTraces + traces
        return allTraces

class Simulator:
    def __init__(self, client, traceReq):
        self.client = client
        self.traceReq = traceReq

    def simulate(self, api):
        time.sleep(5)
        timestamp = time.time()
        timestamp = str(round(timestamp * 1000000))
        print(api.get("api"))
        res = self.client.single_request(api)
        time.sleep(120)
        allTraces = self.traceReq.getAllTrace(timestamp)

        return res, allTraces