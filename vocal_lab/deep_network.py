"""Small temporal Transformer with distinct technique and teacher heads."""
import torch
from torch import nn
from .deep_features import N_MELS,N_FRAMES,AXES,LEVELS
from .sense_features import N_FEATURES

class VocalNet(nn.Module):
    def __init__(self, n_labels, mode="technique"):
        super().__init__()
        if mode not in ("technique","teacher"):raise ValueError("bad mode")
        if mode=="technique" and not 2<=n_labels<=40:raise ValueError("bad label count")
        self.mode=mode
        self.embed=nn.Linear(N_MELS,96)
        self.pos=nn.Parameter(torch.zeros(1,N_FRAMES,96))
        nn.init.normal_(self.pos,std=.02)
        layer=nn.TransformerEncoderLayer(96,4,192,.1,batch_first=True,norm_first=True)
        self.encoder=nn.TransformerEncoder(layer,2,enable_nested_tensor=False)
        self.dsp=nn.Sequential(nn.Linear(N_FEATURES,64),nn.LayerNorm(64),nn.GELU())
        self.fusion=nn.Sequential(nn.Linear(160,128),nn.GELU(),nn.Dropout(.15))
        self.head=nn.Linear(128,n_labels if mode=="technique" else len(AXES)*len(LEVELS))
    def forward(self,mel,dsp,mask):
        z=self.encoder(self.embed(mel)+self.pos,src_key_padding_mask=~mask)
        w=mask.unsqueeze(-1)
        z=(z*w).sum(1)/w.sum(1).clamp_min(1)
        logits=self.head(self.fusion(torch.cat([z,self.dsp(dsp)],dim=1)))
        return logits if self.mode=="technique" else logits.reshape(-1,len(AXES),len(LEVELS))

def masked_loss(logits,target):
    # -1 is missing, disagreement, uncertainty, or not applicable.
    selected=target>=0
    if not selected.any():return None
    return nn.functional.cross_entropy(logits[selected],target[selected])
