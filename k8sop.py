import time

import kubernetes as k8s
from kubernetes import client

class K8sOP:

    def __init__(self):
        k8s.config.load_kube_config()
        self.K8sApi = k8s.client.AppsV1Api()
    
    def get_deployment_instance(self, svc_name, namespace):
        deployments = self.K8sApi.list_namespaced_deployment(namespace)
        ins = None
        for deployment in deployments.items:
            if deployment.metadata.name == svc_name:
                ins = deployment
                break
        return ins

    def scale_deployment_by_instance(self, instance, replicas):
        for retry in range(3):
            instance.spec.replicas = replicas
            try:
                k8sres = self.K8sApi.patch_namespaced_deployment(
                    instance.metadata.name,
                    instance.metadata.namespace,
                    instance
                )
                break
            except client.exceptions.ApiException as e:
                if e.status == 409:
                    print("Version conflict detected. Retrying...")
                    time.sleep(1)
                else:
                    print(f"Exception when scaling deployment: {e}")
                    break
        return None

    def scale_deployment_by_replicas(self, svc_name, namespace, replicas):
        ins = self.get_deployment_instance(svc_name, namespace)
        if ins is None:
            print("Error: No this deployment!")
            return
        self.scale_deployment_by_instance(ins, replicas)