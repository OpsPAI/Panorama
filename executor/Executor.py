import time
import logging
from logging import getLogger

import numpy as np
import torch
import scipy.sparse as sp

from utils.utils import ensure_dir
from utils import loss


class Executor():
    def __init__(
        self, config, data_feature, model, device
    ):
        self.model = model.to(device)
        self.config = config
        self.device = device
        logging.basicConfig(level=logging.INFO)
        self.logger = getLogger()

        self.saved = self.config.get("save_model", False)
        self.save_dir = self.config.get('save_dir', '')
        self.model_name = self.config.get('model_name', '')


        self._scaler = data_feature.get('scaler', None)
        self.lape_dim = config.get('lape_dim', 8)
        self.lap_mx = self._cal_lape(data_feature.get("adj_mx"))
        
        self.epochs = self.config.get('epochs', 10)
        self.train_loss = self.config.get('train_loss', 'mae')
        self.val_loss = self.config.get('val_loss', ['MAE'])
        # optimizer
        self.optimizer_ = self.config.get('optimizer', 'adam')
        self.lr = self.config.get('lr', 0.001)
        self.weight_decay = self.config.get('weight_decay', 0)
        self.lr_beta1 = self.config.get('lr_beta1', 0.9)
        self.lr_beta2 = self.config.get('lr_beta2', 0.999)
        self.lr_betas = (self.lr_beta1, self.lr_beta2)
        self.lr_alpha = self.config.get('lr_alpha', 0.99)
        self.lr_epsilon = self.config.get('lr_epsilon', 1e-8)
        self.lr_momentum = self.config.get('lr_momentum', 0)
        # scheduler
        self.lr_decay = self.config.get('lr_decay', False)
        self.lr_scheduler_type = self.config.get('lr_scheduler', 'multisteplr')
        self.lr_decay_ratio = self.config.get('lr_decay_ratio', 0.1)
        self.milestones = self.config.get('steps', [])
        self.step_size = self.config.get('step_size', 10)
        self.lr_lambda = self.config.get('lr_lambda', lambda x: x)
        self.lr_T_max = self.config.get('lr_T_max', 30)
        self.lr_eta_min = self.config.get('lr_eta_min', 0)
        self.lr_patience = self.config.get('lr_patience', 10)
        self.lr_threshold = self.config.get('lr_threshold', 1e-4)

        self.log_every = self.config.get('log_every', 10)

        self.optimizer = self._build_optimizer()
        self.lr_scheduler = self._build_lr_scheduler()
        self.train_loss_func = loss._build_loss(self.train_loss)

        self.optimizer.zero_grad()

    def get_lape_mx(self):
        return self.lap_mx

    def _calculate_normalized_laplacian(self, adj):
        adj = sp.coo_matrix(adj)
        d = np.array(adj.sum(1))
        isolated_point_num = np.sum(np.where(d, 0, 1))
        d_inv_sqrt = np.power(d, -0.5).flatten()
        d_inv_sqrt[np.isinf(d_inv_sqrt)] = 0.
        d_mat_inv_sqrt = sp.diags(d_inv_sqrt)
        normalized_laplacian = sp.eye(adj.shape[0]) - adj.dot(d_mat_inv_sqrt).transpose().dot(d_mat_inv_sqrt).tocoo()
        return normalized_laplacian, isolated_point_num

    def _cal_lape(self, adj_mx):
        L, isolated_point_num = self._calculate_normalized_laplacian(adj_mx)
        EigVal, EigVec = np.linalg.eig(L.toarray())
        idx = EigVal.argsort()
        EigVal, EigVec = EigVal[idx], np.real(EigVec[:, idx])
        laplacian_pe = torch.from_numpy(EigVec[:, isolated_point_num + 1: self.lape_dim + isolated_point_num + 1]).float()
        laplacian_pe.require_grad = False
        return laplacian_pe

    def _cal_lape_batch(self, batch_adj):
        batch_size, time_len, r, c = batch_adj.shape
        result = torch.zeros((batch_size, time_len, r, self.lape_dim))
        for batch in range(batch_size):
            for t in range(time_len):
                adj_mx = batch_adj[batch, t, :, :]
                if torch.sum(adj_mx) == 0:
                    continue
                result[batch, t, :, :] = self._cal_lape(adj_mx)
        return result

    def save_model(self, save_dir):
        ensure_dir(self.save_dir)
        self.logger.info("Saved model at " + save_dir)
        torch.save((self.model.state_dict(), self.optimizer.state_dict()), save_dir)

    def _build_optimizer(self):
        if self.optimizer_.lower() == 'adam':
            optimizer = torch.optim.Adam(self.model.parameters(), lr=self.lr,
                                         eps=self.lr_epsilon, betas=self.lr_betas, weight_decay=self.weight_decay)
        elif self.optimizer_.lower() == 'sgd':
            optimizer = torch.optim.SGD(self.model.parameters(), lr=self.lr,
                                        momentum=self.lr_momentum, weight_decay=self.weight_decay)
        elif self.optimizer_.lower() == 'adagrad':
            optimizer = torch.optim.Adagrad(self.model.parameters(), lr=self.lr,
                                            eps=self.lr_epsilon, weight_decay=self.weight_decay)
        elif self.optimizer_.lower() == 'rmsprop':
            optimizer = torch.optim.RMSprop(self.model.parameters(), lr=self.lr,
                                            alpha=self.lr_alpha, eps=self.lr_epsilon,
                                            momentum=self.lr_momentum, weight_decay=self.weight_decay)
        elif self.optimizer_.lower() == 'sparse_adam':
            optimizer = torch.optim.SparseAdam(self.model.parameters(), lr=self.lr,
                                               eps=self.lr_epsilon, betas=self.lr_betas)
        else:
            optimizer = torch.optim.Adam(self.model.parameters(), lr=self.lr,
                                         eps=self.lr_epsilon, weight_decay=self.weight_decay)
        return optimizer
    
    def _build_lr_scheduler(self):
        if self.lr_decay:
            if self.lr_scheduler_type.lower() == 'multisteplr':
                lr_scheduler = torch.optim.lr_scheduler.MultiStepLR(
                    self.optimizer, milestones=self.milestones, gamma=self.lr_decay_ratio)
            elif self.lr_scheduler_type.lower() == 'steplr':
                lr_scheduler = torch.optim.lr_scheduler.StepLR(
                    self.optimizer, step_size=self.step_size, gamma=self.lr_decay_ratio)
            elif self.lr_scheduler_type.lower() == 'exponentiallr':
                lr_scheduler = torch.optim.lr_scheduler.ExponentialLR(
                    self.optimizer, gamma=self.lr_decay_ratio)
            elif self.lr_scheduler_type.lower() == 'cosineannealinglr':
                lr_scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
                    self.optimizer, T_max=self.lr_T_max, eta_min=self.lr_eta_min)
            elif self.lr_scheduler_type.lower() == 'lambdalr':
                lr_scheduler = torch.optim.lr_scheduler.LambdaLR(
                    self.optimizer, lr_lambda=self.lr_lambda)
            elif self.lr_scheduler_type.lower() == 'reducelronplateau':
                lr_scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
                    self.optimizer, mode='min', patience=self.lr_patience,
                    factor=self.lr_decay_ratio, threshold=self.lr_threshold)
            else:
                lr_scheduler = None
        else:
            lr_scheduler = None
        return lr_scheduler

    def train_epoch(self, train_dataloader):
        self.model.train()
        losses = []

        for x, graph, ebd_mx, rid_mx, y in train_dataloader:
            x = x.to(self.device)
            y = y.to(self.device)
            output = self.model(x, self._cal_lape_batch(graph).to(self.device), ebd_mx.to(self.device), rid_mx.to(self.device))
            loss = self.train_loss_func(self._scaler.inverse_transform(output),
                                  self._scaler.inverse_transform(y))
            losses.append(loss.item())
            loss.backward()
            self.optimizer.step()
            self.optimizer.zero_grad()
        
        return losses

    def valid_epoch(self, eval_dataloader):
        with torch.no_grad():
            self.model.eval()
            losses = []
            for x, graph, ebd_mx, rid_mx, y in eval_dataloader:
                x = x.to(self.device)
                y = y.to(self.device)
                output = self.model(x, self._cal_lape_batch(graph).to(self.device), ebd_mx.to(self.device), rid_mx.to(self.device))
                loss = self.train_loss_func(self._scaler.inverse_transform(output),
                                    self._scaler.inverse_transform(y))
                losses.append(loss.item())
        return losses

    def train(self, train_dataloader, eval_dataloader):
        self.logger.info('Start training ...')
        min_val_loss = float('inf')

        for epoch in range(self.epochs):
            start_time = time.time()
            losses = self.train_epoch(train_dataloader)
            train_loss = np.mean(losses)
            end_time = time.time()
            train_time = end_time - start_time

            start_time = time.time()
            losses = self.valid_epoch(eval_dataloader)
            val_loss = np.mean(losses)
            end_time = time.time()
            val_time = end_time - start_time

            if self.lr_scheduler is not None:
                if self.lr_scheduler_type.lower() == 'reducelronplateau':
                    self.lr_scheduler.step(val_loss)
                else:
                    self.lr_scheduler.step()

            if (epoch % self.log_every) == 0:
                log_lr = self.optimizer.param_groups[0]['lr']
                message = 'Epoch [{}/{}] train_loss: {:.4f}, val_loss: {:.4f}, lr: {:.6f}, train_time{:.2f}s, val_time{:.2f}'.\
                    format(epoch, self.epochs, train_loss, val_loss,
                           log_lr, train_time, val_time)
                self.logger.info(message)

            if val_loss < min_val_loss:
                if self.saved:
                    model_file_name = self.save_dir + self.model_name + '.pt'
                    self.logger.info('Val loss decrease from {:.4f} to {:.4f}, '
                                      'saving to {}'.format(min_val_loss, val_loss, model_file_name))
                    self.save_model(model_file_name)
                min_val_loss = val_loss


        return min_val_loss
    
    def evaluate(self, test_dataloader):
        self.logger.info('Start evaluating ...')

        truths, preds = [], []
        with torch.no_grad():
            self.model.eval()
            for x, graph, ebd_mx, rid_mx, y in test_dataloader:
                x = x.to(self.device)
                y = y.to(self.device)
                output = self.model(x, self._cal_lape_batch(graph).to(self.device), ebd_mx.to(self.device), rid_mx.to(self.device))
                b, _, n, _ = output.shape
                truths.append(self._scaler.inverse_transform(y))
                preds.append(self._scaler.inverse_transform(output))
        truths = torch.cat(truths, dim=0)
        preds = torch.cat(preds, dim=0)
        for metric in self.val_loss:
            val_loss_func = loss._build_loss(metric)
            val_loss = val_loss_func(truths, preds)
            self.logger.info('{}: {:.4f} '.format(metric, val_loss))

        time_len = truths.shape[1]
        for i in range(time_len):
            self.logger.info('Horizon {}'.format(i + 1))
            for metric in self.val_loss:
                val_loss_func = loss._build_loss(metric)
                val_loss = val_loss_func(truths[:, i], preds[:, i])
                self.logger.info('{}: {:.4f} '.format(metric, val_loss))