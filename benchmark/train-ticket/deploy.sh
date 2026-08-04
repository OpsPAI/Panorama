#!/bin/bash

DEPLOYMENT_FILE1="/home/train-ticket/ts-deployment-part1.yaml"
DEPLOYMENT_FILE2="/home/train-ticket/ts-deployment-part2.yaml"
DEPLOYMENT_FILE3="/home/train-ticket/ts-deployment-part3.yaml"
DEPLOYMENT_FILE4="/home/train-ticket/trainticket-gateway.yaml"

kubectl create -f <(istioctl kube-inject -f $DEPLOYMENT_FILE1)
kubectl create -f <(istioctl kube-inject -f $DEPLOYMENT_FILE2)
kubectl create -f <(istioctl kube-inject -f $DEPLOYMENT_FILE3)
kubectl apply -f $DEPLOYMENT_FILE4