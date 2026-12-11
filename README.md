# Epileptic seizure detection from EEG with a U-Net autoencoder

Bachelor's final project, Computer Science, Universitat Autònoma de Barcelona (2022/23). The full report is in Catalan; this page summarises it in English.

Labelled seizure data is scarce and heavily outnumbered by normal brain activity, so instead of training a classifier on seizures, this project trains a **2D U-Net as an autoencoder on normal (interictal) EEG only**. A seizure is something the model has never seen, so it reconstructs it badly: the reconstruction error (MSE) becomes an anomaly score. A **K-means** classifier on the U-Net encoder's features then measures how well the learned representation separates seizure from non-seizure windows.

Python · PyTorch · MNE · pandas · PyArrow/Parquet · scikit-learn · matplotlib

## Data

[CHB-MIT Scalp EEG Database](https://physionet.org/content/chbmit/1.0.0/) (PhysioNet): continuous recordings of 24 cases with every seizure's start and end annotated. The dataset's index files are in [`raw_data/`](raw_data/); the EDF recordings themselves (about 40 GB) are downloaded from PhysioNet.

- 21 bipolar EEG channels, resampled to 128 Hz.
- Each recording is split into files with no seizure (*normal*) and files with at least one (*seizure*). Training only ever uses *normal* files, so no pre- or post-seizure activity leaks into what the model learns as "normal".
- Four classes: **interictal** (normal), **ictal** (seizure), **preictal** and **postictal** (the 5 seconds before and after each seizure). The data is extremely imbalanced: the vast majority of windows are interictal.

## Method

1. **EEG as images.** Each second of EEG becomes a 128 × 21 matrix (samples × channels), fed to the network as a one-channel image.
2. **U-Net autoencoder.** A U-Net (depth 3) is adapted from image segmentation to this shape: convolutions and max-pooling are changed to 4 × 1 so they run along time, one channel at a time. It is trained with MSE loss to reproduce its input.
3. **Anomaly score.** The MSE between a window and its reconstruction: low for the normal activity the model has learned, high for activity it hasn't.
4. **K-means.** Two clusters (ictal / interictal) on the features from the U-Net's encoder. Preictal and postictal windows are left out for lack of data.

| Setting | Value |
|---|---|
| Training patients | chb01, chb02, chb03, chb05, chb06, chb07, chb08, chb09 |
| Train / validation | 80% of their *normal* files / the other 20% plus all their seizure windows |
| Test | chb10 to chb24, never seen in training: all seizure windows plus the same number of random interictal windows per patient |
| Epochs, batch size, learning rate | 100 (never needed more than 70), 64, 1e-5 |

## Results

**Reconstruction error separates seizures on the validation set.** Normal windows stay near zero; seizure windows reach errors an order of magnitude higher, rising and falling with each seizure:

![MSE per window: training-distribution reference, unseen normal EEG, seizures](docs/mse-validation.png)

**K-means on the encoder's features** (validation, seizure as the positive class):

| | Predicted seizure | Predicted normal |
|---|---|---|
| **Seizure** | 451 | 145 |
| **Normal** | 197 | 503 |

Accuracy **0.736** · precision **0.695** · recall **0.756** · F1 **0.725**

**On unseen patients it depends strongly on the patient.** Mean reconstruction error per class:

| Patient | Interictal | Ictal (seizure) | |
|---|---|---|---|
| chb19 | 0.00052 | 0.17896 | clear separation |
| chb10 | 0.00071 | 0.05331 | clear separation |
| chb15 | 0.00276 | 0.00265 | no separation |
| chb17 | 0.01429 | 0.01864 | heavy overlap |

For the good patients a threshold on the error would flag seizures; for others the seizure windows are hidden among normal ones. Patient chb19 over a whole recording, with its three seizures in orange, green and red:

![Reconstruction error over time for patient chb19](docs/mse-over-time-chb19.png)

## What I'd do next

- Validate with leave-one-patient-out or k-fold instead of a single split.
- Smooth the error over time: seizures show up as sustained rises, not single spikes.
- Use kernels that span several channels (e.g. 4 × 4) so the model learns how channels move together, and test other channel orderings.

## Code

| Path | Job |
|---|---|
| [`workspace/preprocess_data/preprocess_data.py`](workspace/preprocess_data/preprocess_data.py) | EDF → Parquet with MNE, optional resampling |
| [`notebooks/validation.ipynb`](notebooks/validation.ipynb) | The 4 × 1 U-Net, reconstruction error on held-out data from the training patients (histograms, error per window, box plots) |
| [`notebooks/unseen-patients.ipynb`](notebooks/unseen-patients.ipynb) | The same model on patients never seen in training: per-patient error by class and over time |
| [`notebooks/eegds.py`](notebooks/eegds.py) | PyTorch dataset that cuts a recording into 1-second windows |

The notebooks keep their outputs, so the plots can be read on GitHub without running anything. To run them: `pip install -r notebooks/requirements.txt`, convert CHB-MIT with the preprocessing script, and train or provide model weights (the trained weights are not in this repository). Notebook comments are in Catalan.

## License

The code is [MIT](LICENSE): use it, change it, build on it, commercially or not. The CHB-MIT files in `raw_data/` belong to PhysioNet and keep [their own license](https://physionet.org/content/chbmit/1.0.0/).
