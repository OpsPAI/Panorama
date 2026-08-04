import json

import numpy as np

def tail_service(call_orders, service):
    if service not in call_orders.keys() or call_orders[service] == {}:
        return [service]
    call_order = call_orders[service]
    all_services = set()
    tail_services = []
    for k, v in call_order.items():
        all_services.add(k)
        all_services.update(v)
    for svc in all_services:
        if svc in call_order:
            if not call_order[svc]:
                tail_services.extend(tail_service(call_orders, svc))
    return tail_services

file = "./call_order.json"
services = ["ts-route-service", "ts-travel-plan-service", "ts-assurance-service", "ts-execute-service", "ts-inside-payment-service", "ts-config-service", "ts-food-service", "ts-food-map-service", "ts-consign-price-service", "ts-payment-service", "ts-preserve-service", "ts-user-service", "ts-auth-service", "ts-price-service", "ts-contacts-service", "ts-security-service", "ts-order-service", "ts-rebook-service", "ts-ticketinfo-service", "ts-order-other-service", "ts-station-service", "ts-basic-service", "ts-preserve-other-service", "ts-cancel-service", "ts-ui-dashboard", "ts-travel-service", "ts-route-plan-service", "ts-train-service", "ts-travel2-service", "ts-admin-basic-info-service", "ts-consign-service", "ts-notification-service", "ts-seat-service"]

with open(file, "r") as f:
    call_orders = json.load(f)

n = len(services)
ebds = np.zeros((n, n))
for k, v in call_orders.items():
    for k1, v1 in v.items():
        i_tails = tail_service(call_orders, k1)
        for tail in i_tails:
            i = services.index(tail.split(".")[0])
            for v11 in v1:
                j = services.index(v11.split(".")[0])
                if not i == j:
                    ebds[i][j] = 1
                    ebds[j][i] = 1

# assert np.array_equal(result, result.T)
# assert np.all(np.diag(result) == 0)
# print(np.sum(ebds))
ebds = ebds[np.newaxis, :, :]
ebds = np.repeat(ebds, 256, axis=0) # Since ebd in load_generator_train.py ​remains unchanged, it is ​directly expanded​ here into an ​array​ with the ​same length​ as the ​duration.
np.savez("../dataset/ebds.npz", ebds)