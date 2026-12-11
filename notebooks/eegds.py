
import pandas as pd
from torch.utils.data import Dataset
import numpy as np

class EegDataset(Dataset):
    def __init__(self, data: pd.DataFrame, transform=None, window_size=128):
        self.data = data
        self.window_size = window_size
        self.transform = transform

    def __len__(self):
        return self.data.shape[0] // self.window_size

    def __getitem__(self, idx):
        idx = idx * 128
        sample = (self.data.iloc[idx:idx+self.window_size]).to_numpy()
        #np.broadcast_to(self.data_train[shift:shift+self.window_size], (1,self.window_size, self.n_signals))
        if self.transform:
            sample = self.transform(sample)

        return sample
    
    def get_item(self, idx):
        idx = idx * 128
        sample = (self.data.iloc[idx:idx+self.window_size]).to_numpy()
        return sample
    
    def get_random_sample(self):
        row = self.data.sample(n=1)
        # idx = row.index[0]
        idx = np.random.randint(1, self.__len__()-128)
        return self.get_item(idx)
    
    def get_random_samples(self, n_samples):
        samples = []
        for _ in range(n_samples):
            samples.append(self.get_random_sample())
        return samples