import json
import random

import torch
import numpy as np

from dataset.Panorama_dataset import PanoramaDataset
from model.Panorama import Panorama
from executor.Executor import Executor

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
device = torch.device("cuda")
seed = executor_config.get('seed', None)
if seed is not None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True

dataset = PanoramaDataset(data_config)
train_dataloader, eval_dataloader, test_dataloader = dataset.get_data()
data_feature = dataset.get_data_feature()
model = Panorama(model_config, data_feature, device)
executor = Executor(executor_config, data_feature, model, device=device)

executor.train(train_dataloader, eval_dataloader)
executor.model.load_state_dict(torch.load(executor_config["save_dir"] + executor_config["model_name"] + ".pt")[0])
executor.evaluate(test_dataloader)