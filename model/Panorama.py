import math
from functools import partial
from collections import OrderedDict

import torch
import torch.nn as nn
import torch.nn.functional as F

def drop_path(x, drop_prob=0., training=False):
    if drop_prob == 0. or not training:
        return x
    keep_prob = 1 - drop_prob
    shape = (x.shape[0],) + (1,) * (x.ndim - 1)
    random_tensor = keep_prob + torch.rand(shape, dtype=x.dtype, device=x.device)
    random_tensor.floor_()
    output = x.div(keep_prob) * random_tensor
    return output

class DropPath(nn.Module):
    def __init__(self, drop_prob=None):
        super(DropPath, self).__init__()
        self.drop_prob = drop_prob

    def forward(self, x):
        return drop_path(x, self.drop_prob, self.training)

class TokenEmbedding(nn.Module):
    def __init__(self, input_dim, embed_dim, norm_layer=None):
        super().__init__()
        self.token_embed = nn.Linear(input_dim, embed_dim, bias=True)
        self.norm = norm_layer(embed_dim) if norm_layer is not None else nn.Identity()

    def functional_forward(self, x, weights):
        x = F.linear(x, weights['token_embed.weight'], weights['token_embed.bias'])
        if isinstance(self.norm, nn.LayerNorm):
            x = F.layer_norm(x, self.norm.normalized_shape, weights['norm.weight'], weights['norm.bias'])
        else:
            x = self.norm(x)
        return x

    def forward(self, x):
        x = self.token_embed(x)
        x = self.norm(x)
        return x

class LaplacianPE(nn.Module):
    def __init__(self, lape_dim, embed_dim):
        super().__init__()
        self.embedding_lap_pos_enc = nn.Linear(lape_dim, embed_dim)

    def functional_forward(self, lap_mx, weights):
        lap_pos_enc = F.linear(lap_mx, weights['embedding_lap_pos_enc.weight'], weights['embedding_lap_pos_enc.bias'])
        return lap_pos_enc

    def forward(self, lap_mx):
        lap_pos_enc = self.embedding_lap_pos_enc(lap_mx)#.unsqueeze(0).unsqueeze(0)
        return lap_pos_enc

class PositionalEncoding(nn.Module):
    def __init__(self, embed_dim, max_len=100):
        super(PositionalEncoding, self).__init__()
        pe = torch.zeros(max_len, embed_dim).float()
        pe.require_grad = False

        position = torch.arange(0, max_len).float().unsqueeze(1)
        div_term = (torch.arange(0, embed_dim, 2).float() * -(math.log(10000.0) / embed_dim)).exp()

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)

        pe = pe.unsqueeze(0)
        self.register_buffer('pe', pe)

    def forward(self, x):
        return self.pe[:, :x.size(1)].unsqueeze(2).expand_as(x).detach()

class DataEmbedding(nn.Module):
    def __init__(
        self, feature_dim, embed_dim, lape_dim, drop=0., device=torch.device('cpu'),
    ):
        super().__init__()

        self.device = device
        self.embed_dim = embed_dim
        self.feature_dim = feature_dim

        self.value_embedding = TokenEmbedding(feature_dim, embed_dim)
        self.position_encoding = PositionalEncoding(embed_dim)
        self.spatial_embedding = LaplacianPE(lape_dim, embed_dim)
        self.dropout = nn.Dropout(drop)
    
    def functional_forward(self, x, lap_mx, weights):
        value_embed_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('value_embedding.'))
        spatial_embed_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('spatial_embedding.'))
        
        x = self.value_embedding.functional_forward(x[:, :, :, :self.feature_dim], value_embed_weights)
        x += self.position_encoding(x)
        x += self.spatial_embedding.functional_forward(lap_mx, spatial_embed_weights)
        x = self.dropout(x)
        return x

    def forward(self, x, lap_mx):
        origin_x = x
        x = self.value_embedding(origin_x[:, :, :, :self.feature_dim])
        x += self.position_encoding(x)
        x += self.spatial_embedding(lap_mx)
        x = self.dropout(x)
        return x


class SelfAttention(nn.Module):
    def __init__(
        self, dim, spa_num_head, tem_num_head, ebd_num_head, rid_num_head, qkv_bias, attn_drop=0., proj_drop=0., adj_mx=None, device=torch.device('cpu')
    ):
        super().__init__()
        self.num_head = spa_num_head + tem_num_head + ebd_num_head + rid_num_head
        assert dim % self.num_head == 0
        self.spa_num_head = spa_num_head
        self.tem_num_head = tem_num_head
        self.ebd_num_head = ebd_num_head
        self.rid_num_head = rid_num_head
        self.conv_bias = qkv_bias
        self.device = device
        
        self.num_head = spa_num_head + tem_num_head + ebd_num_head + rid_num_head
        self.head_dim = dim // self.num_head
        self.scale = self.head_dim ** (-0.5)
        self.spa_ratio = spa_num_head / self.num_head
        self.tem_ratio = tem_num_head / self.num_head
        self.ebd_ratio = ebd_num_head / self.num_head
        self.rid_ratio = rid_num_head / self.num_head

        self.spa_q_con = nn.Conv2d(dim, int(dim * self.spa_ratio), 1, bias=self.conv_bias)
        self.spa_k_con = nn.Conv2d(dim, int(dim * self.spa_ratio), 1, bias=self.conv_bias)
        self.spa_v_con = nn.Conv2d(dim, int(dim * self.spa_ratio), 1, bias=self.conv_bias)
        self.spa_attn_drop = nn.Dropout(attn_drop)

        self.tem_q_con = nn.Conv2d(dim, int(dim * self.tem_ratio), 1, bias=self.conv_bias)
        self.tem_k_con = nn.Conv2d(dim, int(dim * self.tem_ratio), 1, bias=self.conv_bias)
        self.tem_v_con = nn.Conv2d(dim, int(dim * self.tem_ratio), 1, bias=self.conv_bias)
        self.tem_attn_drop = nn.Dropout(attn_drop)

        self.ebd_q_con = nn.Conv2d(dim, int(dim * self.ebd_ratio), 1, bias=self.conv_bias)
        self.ebd_k_con = nn.Conv2d(dim, int(dim * self.ebd_ratio), 1, bias=self.conv_bias)
        self.ebd_v_con = nn.Conv2d(dim, int(dim * self.ebd_ratio), 1, bias=self.conv_bias)
        self.ebd_attn_drop = nn.Dropout(attn_drop)

        self.rid_q_con = nn.Conv2d(dim, int(dim * self.rid_ratio), 1, bias=self.conv_bias)
        self.rid_k_con = nn.Conv2d(dim, int(dim * self.rid_ratio), 1, bias=self.conv_bias)
        self.rid_v_con = nn.Conv2d(dim, int(dim * self.rid_ratio), 1, bias=self.conv_bias)
        self.rid_attn_drop = nn.Dropout(attn_drop)

        self.proj = nn.Linear(dim, dim)
        self.proj_drop = nn.Dropout(proj_drop)

        self.adj_mask = None
        if not adj_mx is None:
            self.adj_mask = torch.from_numpy(adj_mx).to(self.device)
            self.adj_mask = self.adj_mask.bool()
        
    def functional_forward(self, x, ebd_mx, rid_mx, weights):
        if not ebd_mx is None:
            ebd_mask = ebd_mx.bool().unsqueeze(2).expand(-1, -1, 2, -1, -1)
        if not rid_mx is None:
            rid_mask = rid_mx.bool().unsqueeze(2).expand(-1, -1, 2, -1, -1)
        B, T, N, D = x.shape
        
        def conv2d_functional(x, name):
            x = x.permute(0, 3, 1, 2)
            w = weights[f'{name}.weight']
            b = weights.get(f'{name}.bias')
            x = F.conv2d(x, w, b, stride=1, padding=0)
            x = x.permute(0, 2, 3, 1)
            return x

        spa_q = conv2d_functional(x, 'spa_q_con')
        spa_k = conv2d_functional(x, 'spa_k_con')
        spa_v = conv2d_functional(x, 'spa_v_con')
        spa_q = spa_q.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        spa_k = spa_k.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        spa_v = spa_v.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        spa_attn = (spa_q @ spa_k.transpose(-2, -1)) * self.scale
        if self.adj_mask is not None:
            spa_attn.masked_fill_(~self.adj_mask, -1e10)
        spa_attn = spa_attn.softmax(dim=-1)
        spa_attn = self.spa_attn_drop(spa_attn)
        spa_x = (spa_attn @ spa_v).transpose(2, 3).reshape(B, T, N, int(D * self.spa_ratio))

        tem_q = conv2d_functional(x, 'tem_q_con').permute(0, 2, 1, 3)
        tem_k = conv2d_functional(x, 'tem_k_con').permute(0, 2, 1, 3)
        tem_v = conv2d_functional(x, 'tem_v_con').permute(0, 2, 1, 3)
        tem_q = tem_q.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_k = tem_k.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_v = tem_v.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_attn = (tem_q @ tem_k.transpose(-2, -1)) * self.scale
        tem_attn = tem_attn.softmax(dim=-1)
        tem_attn = self.tem_attn_drop(tem_attn)
        tem_x = (tem_attn @ tem_v).transpose(2, 3).reshape(B, N, T, int(D * self.tem_ratio)).transpose(1, 2)

        ebd_q = conv2d_functional(x, 'ebd_q_con')
        ebd_k = conv2d_functional(x, 'ebd_k_con')
        ebd_v = conv2d_functional(x, 'ebd_v_con')
        ebd_q = ebd_q.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_k = ebd_k.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_v = ebd_v.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_attn = (ebd_q @ ebd_k.transpose(-2, -1)) * self.scale
        if ebd_mask is not None:
            ebd_attn.masked_fill_(~ebd_mask, -1e10)
        ebd_attn = ebd_attn.softmax(dim=-1)
        ebd_attn = self.ebd_attn_drop(ebd_attn)
        ebd_x = (ebd_attn @ ebd_v).transpose(2, 3).reshape(B, T, N, int(D * self.ebd_ratio))

        rid_q = conv2d_functional(x, 'rid_q_con')
        rid_k = conv2d_functional(x, 'rid_k_con')
        rid_v = conv2d_functional(x, 'rid_v_con')
        rid_q = rid_q.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_k = rid_k.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_v = rid_v.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_attn = (rid_q @ rid_k.transpose(-2, -1)) * self.scale
        if rid_mask is not None:
            rid_attn.masked_fill_(~rid_mask, -1e10)
        rid_attn = rid_attn.softmax(dim=-1)
        rid_attn = self.rid_attn_drop(rid_attn)
        rid_x = (rid_attn @ rid_v).transpose(2, 3).reshape(B, T, N, int(D * self.rid_ratio))

        x = F.linear(torch.cat([rid_x, tem_x, ebd_x, spa_x], dim=-1), weights['proj.weight'], weights['proj.bias'])
        x = self.proj_drop(x)
        return x
        
    def forward(self, x, ebd_mx, rid_mx):
        if not ebd_mx is None:
            ebd_mask = ebd_mx.bool()
            ebd_mask = ebd_mask.unsqueeze(2).expand(-1, -1, 2, -1, -1)
        if not rid_mx is None:
            rid_mask = rid_mx.bool()
            rid_mask = rid_mask.unsqueeze(2).expand(-1, -1, 2, -1, -1)
        B, T, N, D = x.shape

        spa_q = self.spa_q_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1) # B, T, N, D -> B, D, T, N -> B, T, N, D * ratio
        spa_k = self.spa_k_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        spa_v = self.spa_v_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        spa_q = spa_q.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4) # B, T, spa_num_head, N, head_dim
        spa_k = spa_k.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        spa_v = spa_v.reshape(B, T, N, self.spa_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        spa_attn = (spa_q @ spa_k.transpose(-2, -1)) * self.scale # B, T, spa_num_head, N, N
        if self.adj_mask is not None:
            spa_attn.masked_fill_(~self.adj_mask, -1e10)
        spa_attn = spa_attn.softmax(dim=-1)
        spa_attn = self.spa_attn_drop(spa_attn)
        spa_x = (spa_attn @ spa_v).transpose(2, 3).reshape(B, T, N, int(D * self.spa_ratio)) # B, T, N, D * ratio

        tem_q = self.tem_q_con(x.permute(0, 3, 1, 2)).permute(0, 3, 2, 1)
        tem_k = self.tem_k_con(x.permute(0, 3, 1, 2)).permute(0, 3, 2, 1)
        tem_v = self.tem_v_con(x.permute(0, 3, 1, 2)).permute(0, 3, 2, 1)
        tem_q = tem_q.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_k = tem_k.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_v = tem_v.reshape(B, N, T, self.tem_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        tem_attn = (tem_q @ tem_k.transpose(-2, -1)) * self.scale
        tem_attn = tem_attn.softmax(dim=-1)
        tem_attn = self.tem_attn_drop(tem_attn)
        tem_x = (tem_attn @ tem_v).transpose(2, 3).reshape(B, N, T, int(D * self.tem_ratio)).transpose(1, 2)

        ebd_q = self.ebd_q_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        ebd_k = self.ebd_k_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        ebd_v = self.ebd_v_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        ebd_q = ebd_q.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_k = ebd_k.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_v = ebd_v.reshape(B, T, N, self.ebd_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        ebd_attn = (ebd_q @ ebd_k.transpose(-2, -1)) * self.scale
        if ebd_mask is not None:
            ebd_attn.masked_fill_(~ebd_mask, -1e10)
        ebd_attn = ebd_attn.softmax(dim=-1)
        ebd_attn = self.ebd_attn_drop(ebd_attn)
        ebd_x = (ebd_attn @ ebd_v).transpose(2, 3).reshape(B, T, N, int(D * self.ebd_ratio))

        rid_q = self.rid_q_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        rid_k = self.rid_k_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        rid_v = self.rid_v_con(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        rid_q = rid_q.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_k = rid_k.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_v = rid_v.reshape(B, T, N, self.rid_num_head, self.head_dim).permute(0, 1, 3, 2, 4)
        rid_attn = (rid_q @ rid_k.transpose(-2, -1)) * self.scale
        if rid_mask is not None:
            rid_attn.masked_fill_(~rid_mask, -1e10)
        rid_attn = rid_attn.softmax(dim=-1)
        rid_attn = self.rid_attn_drop(rid_attn)
        rid_x = (rid_attn @ rid_v).transpose(2, 3).reshape(B, T, N, int(D * self.rid_ratio))

        x = self.proj(torch.cat([rid_x, tem_x, ebd_x, spa_x], dim=-1))
        x = self.proj_drop(x)
        return x
    
class Mlp(nn.Module):
    def __init__(self, in_features, hidden_features=None, out_features=None, act_layer=nn.GELU, drop=0.):
        super().__init__()
        out_features = out_features or in_features
        hidden_features = hidden_features or in_features
        self.fc1 = nn.Linear(in_features, hidden_features)
        self.act = act_layer()
        self.fc2 = nn.Linear(hidden_features, out_features)
        self.drop = nn.Dropout(drop)

    def functional_forward(self, x, weights):
        x = F.linear(x, weights['fc1.weight'], weights['fc1.bias'])
        x = self.act(x)
        x = self.drop(x)
        x = F.linear(x, weights['fc2.weight'], weights['fc2.bias'])
        x = self.drop(x)
        return x

    def forward(self, x):
        x = self.fc1(x)
        x = self.act(x)
        x = self.drop(x)
        x = self.fc2(x)
        x = self.drop(x)
        return x

class EncoderBlock(nn.Module):
    def __init__(
        self, dim, s_num_head, t_num_head, ebd_num_head, rid_num_head, qkv_bias, attn_drop, proj_drop, mlp_ratio, drop_path, act_layer, norm_layer, type_ln, adj_mx, device
    ):
        super().__init__()

        self.type_ln = type_ln
        self.norm1 = norm_layer(dim)
        self.st_attn = SelfAttention(dim, s_num_head, t_num_head, ebd_num_head, rid_num_head, qkv_bias, attn_drop, proj_drop, adj_mx, device)
        self.drop_path = DropPath(drop_path) if drop_path > 0. else nn.Identity()
        self.norm2 = norm_layer(dim)
        mlp_hidden_dim = int(dim * mlp_ratio)
        self.mlp = Mlp(in_features=dim, hidden_features=mlp_hidden_dim, act_layer=act_layer, drop=proj_drop)

    def functional_forward(self, input, ebd_mx=None, rid_mx=None, weights=None):
        if weights is None:
            weights = self.state_dict()

        norm1_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('norm1.'))
        st_attn_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('st_attn.'))
        norm2_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('norm2.'))
        mlp_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('mlp.'))

        def functional_layernorm(x, ln_weights):
            return F.layer_norm(x, self.norm1.normalized_shape, ln_weights['weight'], ln_weights['bias'])

        if self.type_ln == 'pre':
            input = input + self.drop_path(self.st_attn.functional_forward(functional_layernorm(input, norm1_weights), ebd_mx, rid_mx, st_attn_weights))
            input = input + self.drop_path(self.mlp.functional_forward(functional_layernorm(input, norm2_weights), mlp_weights))
        elif self.type_ln == 'post':
            input = functional_layernorm(input + self.drop_path(self.st_attn.functional_forward(input, ebd_mx, rid_mx, st_attn_weights)), norm1_weights)
            input = functional_layernorm(input + self.drop_path(self.mlp.functional_forward(input, mlp_weights)), norm2_weights)
        
        return input

    def forward(self, input, ebd_mx=None, rid_mx=None):
        if self.type_ln == 'pre':
            input = input + self.drop_path(self.st_attn(self.norm1(input), ebd_mx, rid_mx))
            input = input + self.drop_path(self.mlp(self.norm2(input)))
        elif self.type_ln == 'post':
            input = self.norm1(input + self.drop_path(self.st_attn(input, ebd_mx, rid_mx)))
            input = self.norm2(input + self.drop_path(self.mlp(input)))
        return input


class Panorama(nn.Module):
    def __init__(
        self, config, data_feature, device=torch.device("cpu")
    ):
        super().__init__()

        self.input_window = config.get("input_window", 10)
        self.output_window = config.get('output_window', 10)

        self.input_dim = config.get("input_dim", 4)
        self.output_dim = config.get("output_dim", 1)
        self.embed_dim = config.get('embed_dim', 64)
        self.skip_dim = config.get("skip_dim", 256)
        lape_dim = config.get("lape_dim", 8)
        drop = config.get("drop", 0.)

        enc_depth = config.get("enc_depth", 6)
        s_num_head = config.get("s_num_head", 2)
        t_num_head = config.get("t_num_head", 2)
        ebd_num_head = config.get("ebd_num_head", 2)
        rid_num_head = config.get("rid_num_head", 2)
        qkv_bias = config.get("qkv_bias", True)
        attn_drop = config.get("attn_drop", 0.)
        proj_drop = config.get("proj_drop", 0.)
        drop_path = config.get("drop_path", 0.3)
        mlp_ratio = config.get("mlp_ratio", 4)
        act_layer = nn.GELU
        norm_layer = partial(nn.LayerNorm, eps=1e-6)
        type_ln = config.get("type_ln", "pre")

        self.adj_mx = data_feature.get("adj_mx", None)

        self.device = device

        enc_dpr = [x.item() for x in torch.linspace(0, drop_path, enc_depth)]

        self.enc_embed_layer = DataEmbedding(self.input_dim, self.embed_dim, lape_dim, drop, self.device)
        self.encoder_blocks = nn.ModuleList([
            EncoderBlock(
                dim=self.embed_dim, s_num_head=s_num_head, t_num_head=t_num_head, ebd_num_head=ebd_num_head, rid_num_head=rid_num_head, qkv_bias=qkv_bias, attn_drop=attn_drop, proj_drop=proj_drop,
                mlp_ratio=mlp_ratio, drop_path=enc_dpr[i], act_layer=act_layer, norm_layer=norm_layer, type_ln=type_ln, adj_mx=self.adj_mx, device=self.device
            ) for i in range(enc_depth)
        ])
        self.skip_convs = nn.ModuleList([
            nn.Conv2d(
                in_channels=self.embed_dim, out_channels=self.skip_dim, kernel_size=1,
            ) for _ in range(enc_depth)
        ])

        self.end_conv1 = nn.Conv2d(
            in_channels=self.input_window, out_channels=self.output_window, kernel_size=1, bias=True,
        )
        self.end_conv2 = nn.Conv2d(
            in_channels=self.skip_dim, out_channels=self.output_dim, kernel_size=1, bias=True,
        )
    
    def functional_forward(self, x, lap_mx=None, ebd_mx=None, rid_mx=None, weights=None):
        if weights is None:
            weights = self.state_dict()

        embed_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('enc_embed_layer.'))
        encoder_weights_list = [
            OrderedDict((k.split('.', 2)[2], v) for k, v in weights.items() if k.startswith(f'encoder_blocks.{i}.'))
            for i in range(len(self.encoder_blocks))
        ]
        skip_conv_weights_list = [
            OrderedDict((k.split('.', 2)[2], v) for k, v in weights.items() if k.startswith(f'skip_convs.{i}.'))
            for i in range(len(self.skip_convs))
        ]
        end_conv1_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('end_conv1.'))
        end_conv2_weights = OrderedDict((k.split('.', 1)[1], v) for k, v in weights.items() if k.startswith('end_conv2.'))

        enc = self.enc_embed_layer.functional_forward(x, lap_mx, embed_weights)
        skip = 0
        
        for i, encoder_block in enumerate(self.encoder_blocks):
            enc = encoder_block.functional_forward(enc, ebd_mx, rid_mx, encoder_weights_list[i])
            conv_weights = skip_conv_weights_list[i]
            x_permuted = enc.permute(0, 3, 2, 1)
            skip += F.conv2d(x_permuted, conv_weights['weight'], conv_weights['bias'], stride=1, padding=0)
        
        skip = skip.permute(0, 3, 2, 1)
        skip = F.relu(skip)
        skip = F.conv2d(skip, end_conv1_weights['weight'], end_conv1_weights['bias'], stride=1, padding=0)

        skip = skip.permute(0, 3, 2, 1)
        skip = F.relu(skip)
        skip = F.conv2d(skip, end_conv2_weights['weight'], end_conv2_weights['bias'], stride=1, padding=0)
        
        return skip.permute(0, 3, 2, 1)

    def forward(self, x, lap_mx=None, ebd_mx=None, rid_mx=None):
        enc = self.enc_embed_layer(x, lap_mx)
        skip = 0
        for i, encoder_block in enumerate(self.encoder_blocks):
            enc = encoder_block(enc, ebd_mx, rid_mx)
            skip += self.skip_convs[i](enc.permute(0, 3, 2, 1))
        skip = self.end_conv1(F.relu(skip.permute(0, 3, 2, 1)))
        skip = self.end_conv2(F.relu(skip.permute(0, 3, 2, 1)))
        return skip.permute(0, 3, 2, 1)
