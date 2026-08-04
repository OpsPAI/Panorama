import numpy as np
import scipy.sparse as sp
import torch

def _calculate_normalized_laplacian(adj):
        adj = sp.coo_matrix(adj)
        d = np.array(adj.sum(1))
        isolated_point_num = np.sum(np.where(d, 0, 1))
        d_inv_sqrt = np.power(d, -0.5).flatten()
        d_inv_sqrt[np.isinf(d_inv_sqrt)] = 0.
        d_mat_inv_sqrt = sp.diags(d_inv_sqrt)
        normalized_laplacian = sp.eye(adj.shape[0]) - adj.dot(d_mat_inv_sqrt).transpose().dot(d_mat_inv_sqrt).tocoo()
        return normalized_laplacian, isolated_point_num

def _cal_lape(adj_mx, lape_dim):
    L, isolated_point_num = _calculate_normalized_laplacian(adj_mx)
    EigVal, EigVec = np.linalg.eig(L.toarray())
    idx = EigVal.argsort()
    EigVal, EigVec = EigVal[idx], np.real(EigVec[:, idx])

    laplacian_pe = torch.from_numpy(EigVec[:, isolated_point_num + 1: lape_dim + isolated_point_num + 1]).float()
    laplacian_pe.require_grad = False
    return laplacian_pe

def _cal_lape_batch(batch_adj, lape_dim):
    batch_size, time_len, r, c = batch_adj.shape
    result = torch.zeros((batch_size, time_len, r, lape_dim))
    for batch in range(batch_size):
        for t in range(time_len):
            adj_mx = batch_adj[batch, t, :, :]
            if torch.sum(adj_mx) == 0:
                continue
            lape = _cal_lape(adj_mx, lape_dim)
            if lape.shape != (33, 8):
                continue
            result[batch, t, :, :] = lape
    return result