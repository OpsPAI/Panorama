import json

import numpy as np
import torch

from scipy.interpolate import interp1d

def interpolate_zeros(metric_seq):
    original_mask = (metric_seq == 0)

    if not original_mask.any():
        return metric_seq.copy()

    valid_indices = np.where(~original_mask)[0]
    valid_values = metric_seq[valid_indices]

    if len(valid_indices) == 0:
        return metric_seq.copy()
    if len(valid_indices) == 1:
        return np.full_like(metric_seq, valid_values[0])

    interp_func = interp1d(
        valid_indices, 
        valid_values, 
        kind='linear',
        fill_value='extrapolate'
    )
    interpolated = interp_func(np.arange(len(metric_seq)))

    filled = np.where(original_mask, interpolated, metric_seq)
    residual_mask = (filled == 0)
    
    last_valid = None
    for i in range(len(filled)):
        if filled[i] != 0:
            last_valid = filled[i]
        elif last_valid is not None:
            filled[i] = last_valid

    next_valid = None
    for i in range(len(filled)-1, -1, -1):
        if filled[i] != 0:
            next_valid = filled[i]
        elif next_valid is not None:
            filled[i] = next_valid

    return filled

def data_process(log_file, save_file, interval, services, metrics, save):
    timeLen = 0
    metrics_result = {}
    for service in services:
        metrics_result[service] = {}
        for metric in metrics:
            file = log_file + "{}_{}_{}.log".format(interval, service, metric)
            metric_seq = np.genfromtxt(file, dtype=np.double)
            # metric_seq = interpolate_zeros(metric_seq)
            metric_seq = metric_seq[:, np.newaxis]
            metrics_result[service][metric] = metric_seq
            timeLen = len(metric_seq)

    data_result = torch.tensor([])
    for i in range(timeLen):
        result = []
        for metric in metrics:
            data = []
            for service in services:
                data.append(metrics_result[service][metric][i])
            data = np.vstack(data)
            data = torch.tensor(np.array(data), dtype=torch.float32)
            result.append(data)
        result = torch.cat(result, dim=1)
        result = torch.unsqueeze(result, dim=0)
        data_result = torch.cat((data_result, result), dim=0)
    data_result = data_result.numpy()
    if save:
        print("saved data shape: {}".format(data_result.shape))
        np.savez(save_file, data_result)
    return data_result

if __name__ == "__main__":
    with open("./config/metric_fetch_train.json", "r") as f:
        config = json.load(f)

    services = config.get("services")
    metrics = config.get("metrics")
    interval = config.get("interval")
    save_dir = config.get("save_dir")
    date_save = "./dataset/data/data.npz"
    data_process(save_dir, date_save, interval, services, metrics, True)