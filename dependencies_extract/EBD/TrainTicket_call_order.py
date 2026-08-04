import time
import json

from trace_simulate import Client
from trace_simulate import TraceReq
from trace_simulate import Simulator
from traces_process import TraceProcessor
from call_order_miner import DependencyMiner

from TrainTicket_api import TrainTicket_API


# filter out microservices, modified as needed
def service_filter(service):
    return service.startswith("ts")

with open("../config/TrainTicket_api_list.json", "r") as f:
    config = json.load(f)

base_url = config.get("base_url")
jaeger_url = config.get("jaeger_url")
client = Client(base_url)
traceReq = TraceReq(jaeger_url, service_filter)
simulator = Simulator(client, traceReq)
traceProcessor = TraceProcessor()
dependencyMiner = DependencyMiner(traceProcessor)

Gateway = config.get("Gateway")

trainTicket_api = TrainTicket_API(simulator, dependencyMiner, Gateway)
result = trainTicket_api.run()
with open("./call_order.json", "w") as f:
    json.dump(result, f)