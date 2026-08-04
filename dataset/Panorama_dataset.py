import numpy as np

from utils import utils
from dataset.abstract_dataset import AbstractDataset
from utils.normalization import StandardScaler, NormalScaler, NoneScaler, \
    MinMax01Scaler, MinMax11Scaler, LogScaler
from dataset.dataloader import generate_dataloader

class PanoramaDataset(AbstractDataset):
    
    def __init__(self, config):
        self.data_path = config.get("data_path")
        self.graph_path = config.get("graph_path")
        self.did_mx_path = config.get("did_mx_path")
        self.ebd_mx_path = config.get("ebd_mx_path")
        self.rid_mx_path = config.get("rid_mx_path")
        self.input_window = config.get("input_window")
        self.output_window = config.get("output_window")
        self.train_rate = config.get("train_rate")
        self.eval_rate = config.get("eval_rate")
        self.input_dim = config.get("input_dim")
        self.output_dim = config.get("output_dim")
        self.scaler_type = config.get("scaler_type")
        self.feature_name = None
        self.batch_size = config.get("batch_size")
        self.num_workers = config.get("num_workers")
        self.pad_with_last_sample = config.get("pad_with_last_sample")
        self.distributed = config.get("distributed")

        self.scaler = None
        self.node_num = None

        if self.did_mx_path.endswith(".npz") or self.did_mx_path.endswith(".npy"):
            self.did_mx = np.load(self.did_mx_path)['arr_0']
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
            scaler = NormalScaler(maxx=max(x_train.max(), y_train.max()))
        elif scaler_type == "standard":
            scaler = StandardScaler(mean=x_train.mean(), std=x_train.std())
        elif scaler_type == "minmax01":
            scaler = MinMax01Scaler(
                maxx=max(x_train.max(), y_train.max()), minn=min(x_train.min(), y_train.min()))
        elif scaler_type == "minmax11":
            scaler = MinMax11Scaler(
                maxx=max(x_train.max(), y_train.max()), minn=min(x_train.min(), y_train.min()))
        elif scaler_type == "log":
            scaler = LogScaler()
        elif scaler_type == "none":
            scaler = NoneScaler()
        else:
            raise ValueError('Scaler type error!')
        return scaler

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

    def generate_input_data(self, data, graph):
        num_samples = data.shape[0]
        x_offsets = np.sort(np.concatenate((np.arange(-self.input_window + 1, 1, 1),)))
        y_offsets = np.sort(np.arange(1, self.output_window + 1, 1))

        x, graphs, ebd_mxs, rid_mxs, y = [], [], [], [], []
        min_t = abs(min(x_offsets))
        max_t = abs(num_samples - abs(max(y_offsets)))
        for t in range(min_t, max_t):
            x_t = data[t + x_offsets, ...]
            graph_t = graph[t + x_offsets, ...]
            ebd_mx_t = self.ebd_mx[t + x_offsets, ...]
            rid_mx_t = self.rid_mx[t + x_offsets, ...]
            y_t = data[t + y_offsets, ...]
            x.append(x_t)
            graphs.append(graph_t)
            ebd_mxs.append(ebd_mx_t)
            rid_mxs.append(rid_mx_t)
            y.append(y_t)
        x = np.stack(x, axis=0)
        graphs = np.stack(graphs, axis=0)
        ebd_mxs = np.stack(ebd_mxs, axis=0)
        rid_mxs = np.stack(rid_mxs, axis=0)
        y = np.stack(y, axis=0)
        return x, graphs, ebd_mxs, rid_mxs, y

    def generate_data(self):
        raw_data = self.load_data()
        raw_graph = self.load_graph()
        x, graphs, ebd_mxs, rid_mxs, y = self.generate_input_data(raw_data, raw_graph)
        return x, graphs, ebd_mxs, rid_mxs, y


    def split_train_val_test(self, x, graphs, ebd_mxs, rid_mxs, y):
        test_rate = 1 - self.train_rate - self.eval_rate
        num_samples = x.shape[0]
        num_test = round(num_samples * test_rate)
        num_train = round(num_samples * self.train_rate)
        num_val = num_samples - num_test - num_train
        x_train, graph_train, ebd_mx_train, rid_mx_train, y_train = x[:num_train], graphs[:num_train], ebd_mxs[:num_train], rid_mxs[:num_train], y[:num_train]
        x_val, graphs_val, ebd_mx_val, rid_mx_val, y_val = x[num_train: num_train + num_val], graphs[num_train: num_train + num_val], ebd_mxs[num_train: num_train + num_val], rid_mxs[num_train: num_train + num_val], y[num_train: num_train + num_val]
        x_test, graphs_test, ebd_mx_test, rid_mx_test, y_test = x[-num_test:], graphs[-num_test:], ebd_mxs[-num_test:], rid_mxs[-num_test:], y[-num_test:]

        return x_train, graph_train, ebd_mx_train, rid_mx_train, y_train, x_val, graphs_val, ebd_mx_val, rid_mx_val, y_val, x_test, graphs_test, ebd_mx_test, rid_mx_test, y_test

    def generate_train_val_test(self):
        x, graphs, ebd_mxs, rid_mxs, y = self.generate_data()
        return self.split_train_val_test(x, graphs, ebd_mxs, rid_mxs, y)

    def get_data(self):
        x_train, graph_train, ebd_mx_train, rid_mx_train, y_train, \
        x_val, graphs_val, ebd_mx_val, rid_mx_val, y_val, \
        x_test, graphs_test, ebd_mx_test, rid_mx_test, y_test = self.generate_train_val_test()

        self.scaler = self._get_scalar(self.scaler_type,
                                       x_train[..., :self.input_dim], y_train[..., :self.output_dim])
        
        x_train = self.scaler.transform(x_train[..., :self.input_dim])
        y_train = self.scaler.transform(y_train[..., :self.output_dim])
        x_val = self.scaler.transform(x_val[..., :self.input_dim])
        y_val = self.scaler.transform(y_val[..., :self.output_dim])
        x_test = self.scaler.transform(x_test[..., :self.input_dim])
        y_test = self.scaler.transform(y_test[..., :self.output_dim])

        train_data = list(zip(x_train, graph_train, ebd_mx_train, rid_mx_train, y_train))
        eval_data = list(zip(x_val, graphs_val, ebd_mx_val, rid_mx_val, y_val))
        test_data = list(zip(x_test, graphs_test, ebd_mx_test, rid_mx_test, y_test))
        self.train_dataloader, self.eval_dataloader, self.test_dataloader = \
            generate_dataloader(train_data, eval_data, test_data, self.feature_name,
                                self.batch_size, self.num_workers, pad_with_last_sample=self.pad_with_last_sample,
                                distributed=self.distributed)
    
        return self.train_dataloader, self.eval_dataloader, self.test_dataloader
    
    def get_data_feature(self):
        return {"scaler": self.scaler,
                "did_mx": self.did_mx,
                "ebd_mx": self.ebd_mx,
                "rid_mx": self.rid_mx,
                "node_num": self.node_num
                }