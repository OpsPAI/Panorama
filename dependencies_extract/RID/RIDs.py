import json
import numpy as np
import kubernetes as k8s
from kubernetes import client

class RIDMiner:
    def __init__(self):
        k8s.config.load_kube_config()
        self.v1 = client.CoreV1Api()

    def get_rid(self, namespace, services):
        service_idx_map = {svc: i for i, svc in enumerate(services)}
        n_services = len(services)
        RID_mx = np.zeros((n_services, n_services))

        try:
            res = self.v1.list_namespaced_pod(namespace=namespace)
        except Exception as e:
            raise RuntimeError(f"Failed to list pods: {e}")

        node_service_map = {}
        for pod in res.items:
            node_name = pod.spec.node_name
            pod_labels = pod.metadata.labels or {}
            service_name = pod_labels.get("app")

            if not service_name:
                # 跳过未标注 app 的 Pod
                continue

            if node_name not in node_service_map:
                node_service_map[node_name] = set()
            node_service_map[node_name].add(service_name)

        for service_set in node_service_map.values():
            service_list = list(service_set)
            for i in range(len(service_list)):
                si = service_list[i]
                if si not in service_idx_map:
                    continue
                for j in range(i + 1, len(service_list)):
                    sj = service_list[j]
                    if sj not in service_idx_map:
                        continue
                    idx_i = service_idx_map[si]
                    idx_j = service_idx_map[sj]
                    RID_mx[idx_i][idx_j] = 1
                    RID_mx[idx_j][idx_i] = 1
        return RID_mx
