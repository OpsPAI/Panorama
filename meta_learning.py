import random
import json

import torch
import numpy as np

from dataset.MetaDataset import MetaPanoramaDataset
from model.Panorama import Panorama
from executor.MetaExecutor import MetaExecutor

executor_config = {
    "lr": 0.0001,
    "model_name": "train_specific",
    # "lape_dim": 5,
    "seed": 2025,
    "save_model": True,
    "save_dir": "./checkpoints/",
    "epochs": 2000,
    "meta_learning": False,
    "base_model_name": None # base model for meta-learning
}

with open("./config/model.json", "r") as f:
    model_config = json.load(f)
with open("./config/dataset_config.json", "r") as f:
    data_config = json.load(f)
# if torch.cuda.is_available():
#     device = torch.device("cuda")
# else:
#     device = torch.device("cpu")

device = torch.device("cpu")
seed = executor_config.get('seed', None)
if seed is not None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True

dataset = MetaPanoramaDataset(data_config)
train_dataloader, eval_dataloader, test_dataloader = dataset.get_data()
data_feature = dataset.get_data_feature()
model = Panorama(model_config, data_feature, device)
executor = MetaExecutor(executor_config, data_feature, model, device=device)
base_moedel_name = executor_config.get("base_model_name")
if base_moedel_name is not None:
    model.load_state_dict(torch.load(f"./checkpoints/{base_moedel_name}.pt")[0])
executor.train(train_dataloader, eval_dataloader)