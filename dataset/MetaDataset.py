import numpy as np
import torch
import copy
from torch.utils.data import DataLoader, Dataset
from torch.utils.data.distributed import DistributedSampler
from functools import partial

from dataset.abstract_dataset import AbstractDataset
from utils import utils
from utils.normalization import StandardScaler, NormalScaler, NoneScaler, \
    MinMax01Scaler, MinMax11Scaler, LogScaler
from utils.batch import Batch

class ListDataset(Dataset):
    def __init__(self, data):
        self.data = data

    def __getitem__(self, index):
        return self.data[index]

    def __len__(self):
        return len(self.data)

class SingleSetDataset(Dataset):

    def __init__(self, x, graph, ebd_mx, rid_mx, y):
        self.x = torch.from_numpy(x).float()
        self.graph = torch.from_numpy(graph).float()
        self.ebd_mx = torch.from_numpy(ebd_mx).float()
        self.rid_mx = torch.from_numpy(rid_mx).float()
        self.y = torch.from_numpy(y).float()

    def __len__(self):
        return self.x.shape[0]

    def __getitem__(self, idx):
        return (
            self.x[idx],
            self.graph[idx],
            self.ebd_mx[idx],
            self.rid_mx[idx],
            self.y[idx]
        )

class MetaTaskDataset:
    def __init__(self, data, support_size, query_size):
        self.x, self.graph, self.ebd_mx, self.rid_mx, self.y = data
        self.num_samples = self.x.shape[0]
        
        indices = np.random.permutation(self.num_samples)
        support_indices = indices[:support_size]
        query_indices = indices[support_size:support_size+query_size]

        self.support_dataset = SingleSetDataset(
            self.x[support_indices],
            self.graph[support_indices],
            self.ebd_mx[support_indices],
            self.rid_mx[support_indices],
            self.y[support_indices]
        )
        self.query_dataset = SingleSetDataset(
            self.x[query_indices],
            self.graph[query_indices],
            self.ebd_mx[query_indices],
            self.rid_mx[query_indices],
            self.y[query_indices]
        )

def generate_meta_dataloader(task_list, meta_batch_size, num_workers, shuffle):
    dataloaders = [{
        "support_dataloader": DataLoader(
            dataset=task.support_dataset,
            batch_size=meta_batch_size,
            num_workers=num_workers,
            shuffle=shuffle,
        ),
        "query_dataloader": DataLoader(
            dataset=task.query_dataset,
            batch_size=meta_batch_size,
            num_workers=num_workers,
            shuffle=shuffle,
        )
    }for task in task_list]
    return dataloaders


class MetaPanoramaDataset(AbstractDataset):
    
    def __init__(self, config):
        self.data_path = config.get("data_path")
        self.graph_path = config.get("graph_path")
        self.adj_mx_path = config.get("adj_mx_path")
        self.ebd_mx_path = config.get("ebd_mx_path")
        self.rid_mx_path = config.get("rid_mx_path")
        self.input_window = config.get("input_window")
        self.output_window = config.get("output_window")
        self.input_dim = config.get("input_dim")
        self.output_dim = config.get("output_dim")
        self.train_rate = config.get("train_rate")
        self.eval_rate = config.get("eval_rate")
        
        self.meta_batch_size = config.get("meta_batch_size", 16)
        self.support_size = config.get("support_size", 20)
        self.query_size = config.get("query_size", 20)
        
        self.scaler_type = config.get("scaler_type")
        self.feature_name = None
        self.num_workers = config.get("num_workers")
        self.distributed = config.get("distributed")

        self.scaler = None
        self.node_num = None

        if self.adj_mx_path.endswith(".npz") or self.adj_mx_path.endswith(".npy"):
            self.adj_mx = np.load(self.adj_mx_path)['arr_0']
        else:
            raise NotImplementedError("type of flie loading not implemented")
        if self.ebd_mx_path.endswith(".npz") or self.ebd_mx_path.endswith(".npy"):
            self.ebd_mx = np.load(self.ebd_mx_path)['arr_0']
        else:
            raise NotImplementedError("type of flie loading not implemented")
        if self.rid_mx_path.endswith(".npz") or self.rid_mx_path.endswith(".npy"):
            self.rid_mx = np.load(self.rid_mx_path)['arr_0']
        else:
            raise NotImplementedError("type of flie loading not implemented")
    
    def _get_scalar(self, scaler_type, x_train, y_train):
        if scaler_type == "normal":
            x_scaler = NormalScaler(maxx=x_train.max())
            y_scaler = NormalScaler(maxx=y_train.max())
        elif scaler_type == "standard":
            x_scaler = StandardScaler(mean=x_train.mean(), std=x_train.std())
            y_scaler = StandardScaler(mean=y_train.mean(), std=y_train.std())
        elif scaler_type == "minmax01":
            x_scaler = MinMax01Scaler(maxx=x_train.max(), minn=x_train.min())
            y_scaler = MinMax01Scaler(maxx=y_train.max(), minn=y_train.min())
        elif scaler_type == "minmax11":
            x_scaler = MinMax11Scaler(maxx=x_train.max(), minn=x_train.min())
            y_scaler = MinMax11Scaler(maxx=y_train.max(), minn=y_train.min())
        elif scaler_type == "log":
            x_scaler, y_scaler = LogScaler(), LogScaler()
        elif scaler_type == "none":
            x_scaler, y_scaler = NoneScaler(), NoneScaler()
        else:
            raise ValueError('Scaler type error!')

        return {"x": x_scaler, "y": y_scaler}



    def load_data(self):
        if not utils.dir_exists(self.data_path):
            raise ValueError("Data file {} not exist!".format(self.data_path))
        
        if self.data_path.endswith(".npz") or self.data_path.endswith(".npy"):
            raw_data = np.load(self.data_path)['arr_0']
        else:
            raise NotImplementedError("type of flie loading not implemented")
        self.node_num = raw_data.shape[1]
        return raw_data
    
    def load_graph(self):
        if not utils.dir_exists(self.graph_path):
            raise ValueError("Graph file {} not exist!".format(self.graph_path))
        
        if self.graph_path.endswith(".npz") or self.graph_path.endswith(".npy"):
            raw_graph = np.load(self.graph_path)['arr_0']
        else:
            raise NotImplementedError("type of flie loading not implemented")
        return raw_graph

    def generate_input_data(self, data, graph, ebd_mx, rid_mx):
        num_tasks, num_samples = data.shape[0], data.shape[1]
        x_offsets = np.sort(np.concatenate((np.arange(-self.input_window + 1, 1, 1),)))
        y_offsets = np.sort(np.arange(1, self.output_window + 1, 1))
        
        all_x, all_graphs, all_ebd_mxs, all_rid_mxs, all_y = [], [], [], [], []
        min_t = abs(min(x_offsets))
        max_t = abs(num_samples - abs(max(y_offsets)))

        for task in range(num_tasks):
            x, graphs, ebd_mxs, rid_mxs, y = [], [], [], [], []
            for t in range(min_t, max_t):
                x_t = data[task, t + x_offsets, ...]
                graph_t = graph[task, t + x_offsets, ...]
                ebd_mx_t = ebd_mx[task, t + x_offsets, ...]
                rid_mx_t = rid_mx[task, t + x_offsets, ...]
                y_t = data[task, t + y_offsets, ...]
                x.append(x_t)
                graphs.append(graph_t)
                ebd_mxs.append(ebd_mx_t)
                rid_mxs.append(rid_mx_t)
                y.append(y_t)
            all_x.append(x)
            all_graphs.append(graphs)
            all_ebd_mxs.append(ebd_mxs)
            all_rid_mxs.append(rid_mxs)
            all_y.append(y)
        
        all_x = np.stack(all_x, axis=0)
        all_graphs = np.stack(all_graphs, axis=0)
        all_ebd_mxs = np.stack(all_ebd_mxs, axis=0)
        all_rid_mxs = np.stack(all_rid_mxs, axis=0)
        all_y = np.stack(all_y, axis=0)
        
        return all_x, all_graphs, all_ebd_mxs, all_rid_mxs, all_y


    def generate_tasks(self):
        raw_data = self.load_data()
        raw_graph = self.load_graph()
        
        test_rate = 1 - self.train_rate - self.eval_rate
        task_num = raw_data.shape[0]
        num_test = round(task_num * test_rate)
        num_train = round(task_num * self.train_rate)
        num_val = task_num - num_test - num_train
        
        train_x, train_graphs, train_ebd_mxs, train_rid_mxs, train_y = self.generate_input_data(
            raw_data[:num_train], 
            raw_graph[:num_train], 
            self.ebd_mx[:num_train], 
            self.rid_mx[:num_train])
        val_x, val_graphs, val_ebd_mxs, val_rid_mxs, val_y = self.generate_input_data(
            raw_data[num_train: num_train + num_val], 
            raw_graph[num_train: num_train + num_val], 
            self.ebd_mx[num_train: num_train + num_val], 
            self.rid_mx[num_train: num_train + num_val])
        test_x, test_graphs, test_ebd_mxs, test_rid_mxs, test_y = self.generate_input_data(
            raw_data[-num_test:], 
            raw_graph[-num_test:], 
            self.ebd_mx[-num_test:], 
            self.rid_mx[-num_test:])
        
        self.scaler = self._get_scalar(self.scaler_type, train_x[..., :self.input_dim], train_y[..., :self.output_dim])

        train_x = self.scaler["x"].transform(train_x[..., :self.input_dim])
        train_y = self.scaler["y"].transform(train_y[..., :self.output_dim])
        val_x = self.scaler["x"].transform(val_x[..., :self.input_dim])
        val_y = self.scaler["y"].transform(val_y[..., :self.output_dim])
        test_x = self.scaler["x"].transform(test_x[..., :self.input_dim])
        test_y = self.scaler["y"].transform(test_y[..., :self.output_dim])
       
        train_tasks = [MetaTaskDataset(
            (train_x[i],
             train_graphs[i],
             train_ebd_mxs[i],
             train_rid_mxs[i],
             train_y[i]),
            self.support_size,
            self.query_size
        ) for i in range(train_x.shape[0])]

        val_tasks = [MetaTaskDataset(
            (val_x[i],
             val_graphs[i],
             val_ebd_mxs[i],
             val_rid_mxs[i],
             val_y[i]),
            self.support_size,
            self.query_size
        ) for i in range(val_x.shape[0])]

        test_tasks = [MetaTaskDataset(
            (test_x[i],
             test_graphs[i],
             test_ebd_mxs[i],
             test_rid_mxs[i],
             test_y[i]),
            self.support_size,
            self.query_size
        ) for i in range(test_x.shape[0])]

        return train_tasks, val_tasks, test_tasks

    def get_data(self):
        train_tasks, val_tasks, test_tasks = self.generate_tasks()
        self.train_dataloader = generate_meta_dataloader(
            task_list=train_tasks, 
            meta_batch_size=self.meta_batch_size, 
            num_workers=self.num_workers, 
            shuffle=True
        )
        self.eval_dataloader = generate_meta_dataloader(
            task_list=val_tasks,
            meta_batch_size=self.meta_batch_size,
            num_workers=self.num_workers,
            shuffle=False
        )
        self.test_dataloader = generate_meta_dataloader(
            task_list=test_tasks,
            meta_batch_size=self.meta_batch_size,
            num_workers=self.num_workers,
            shuffle=False
        )

        return self.train_dataloader, self.eval_dataloader, self.test_dataloader

    def get_data_feature(self):
        return {"scaler": self.scaler,
                "adj_mx": self.adj_mx,
                "ebd_mx": self.ebd_mx,
                "rid_mx": self.rid_mx,
                "node_num": self.node_num
                }