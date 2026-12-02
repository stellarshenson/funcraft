import os
os.environ["CUDA_DEVICE_ORDER"]="PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"]="0"
import torch
from flash_attn import flash_attn_func
print(torch.cuda.get_device_name(0))
q=torch.randn(1,128,8,64,device="cuda",dtype=torch.bfloat16)
o=flash_attn_func(q,q,q,causal=True); torch.cuda.synchronize(); print(o.shape, o.float().abs().mean().item())
import torch.nn.functional as F
k=torch.randn_like(q); v=torch.randn_like(q)
a=flash_attn_func(q,k,v,causal=True).float()
b=F.scaled_dot_product_attention(q.transpose(1,2),k.transpose(1,2),v.transpose(1,2),is_causal=True).transpose(1,2).float()
print("max abs diff vs sdpa", (a-b).abs().max().item())
