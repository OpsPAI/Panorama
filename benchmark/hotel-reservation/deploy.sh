#!/bin/bash

TARGET_DIR="./kubernetes_app/"

for subdir in "$TARGET_DIR"/*; do
  if [ -d "$subdir" ]; then
    for yaml_file in "$subdir"/*.yaml; do
      if [ -f "$yaml_file" ]; then
        kubectl create -f <(istioctl kube-inject -f "$yaml_file")
      fi
    done
  fi
done
