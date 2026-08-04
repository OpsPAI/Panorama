import requests
import json

import numpy as np

from utils.utils import ensure_dir, dir_exists

with open("./config/metric_fetch.json", "r") as f:
    data = json.load(f)
services = data.get("services")
namespace = data.get("namespace")
n = len(services)
adj_mx = np.zeros((n, n))

dependencies_file = "./dependencies.json"

with open(dependencies_file, "r") as f:
    data = json.load(f)
dependencies = data.get("data")
for dependency in dependencies:
    parent = dependency.get("parent")
    child = dependency.get("child")
    if parent in services and child in services:
        i = services.index(parent)
        j = services.index(child)
        adj_mx[i][j] = 1
        adj_mx[j][i] = 1
    else:
        print(f"Parent: {parent}, Child: {child}")

assert np.array_equal(adj_mx, adj_mx.T)
print(np.sum(adj_mx))
np.savez("./dataset/adj_mx.npz", adj_mx)
