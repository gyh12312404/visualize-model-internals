"""A deterministic, dependency-light ViT fixture for real trace integration tests."""

import torch
from torch import nn


class TinyBlock(nn.Module):
    def __init__(self, width=16, heads=2):
        super().__init__()
        self.norm1 = nn.LayerNorm(width)
        self.attn = nn.MultiheadAttention(width, heads, batch_first=True)
        self.norm2 = nn.LayerNorm(width)
        self.mlp = nn.Sequential(nn.Linear(width, width * 2), nn.GELU(), nn.Linear(width * 2, width))
        self.last_attention = None
        self.last_hidden = None

    def forward(self, x):
        q = self.norm1(x)
        update, weights = self.attn(q, q, q, need_weights=True, average_attn_weights=False)
        x = x + update
        x = x + self.mlp(self.norm2(x))
        self.last_attention = weights.detach()
        self.last_hidden = x.detach()
        return x


class TinyViT(nn.Module):
    def __init__(self):
        super().__init__()
        self.patch_embed = nn.Conv2d(3, 16, kernel_size=8, stride=8)
        self.cls = nn.Parameter(torch.zeros(1, 1, 16))
        self.position = nn.Parameter(torch.zeros(1, 17, 16))
        self.blocks = nn.ModuleList([TinyBlock(), TinyBlock()])
        self.norm = nn.LayerNorm(16)
        self.head = nn.Linear(16, 3)

    def forward(self, image):
        x = self.patch_embed(image).flatten(2).transpose(1, 2)
        x = torch.cat([self.cls.expand(x.shape[0], -1, -1), x], dim=1) + self.position
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x[:, 0]))
