#!/bin/bash

DEPLOYMENT_FILE1="./boutique.yaml"
DEPLOYMENT_FILE2="./boutique-gateway.yaml"

kubectl create -f <(istioctl kube-inject -f $DEPLOYMENT_FILE1)
kubectl apply -f $DEPLOYMENT_FILE2