# Graph Convolutional Networks for Relational Link Prediction

This repository contains a TensorFlow implementation of Relational Graph Convolutional Networks (R-GCN), as well as experiments on relational link prediction. The description of the model and the results can be found in our paper:

**Local syllabus/ESCO dataset:** The old datasets have been replaced by the original
CSV export in `data/Test_Data/final_kg_export`. Windows defaults to `data/Test_Data` with
`settings/gcn_test_data.exp`. See [Vietnamese setup and data documentation](DATA_TEST_DATA.md)
for ZIP/CSV import, training, output files, and evaluation limitations.

[Modeling Relational Data with Graph Convolutional Networks](https://arxiv.org/abs/1703.06103). Michael Schlichtkrull, Thomas N. Kipf, Peter Bloem, Rianne van den Berg, Ivan Titov, Max Welling (ArXiv 2017)

**Requirements**

* TensorFlow (1.4)

**Running demo**

We provide a bash script to run a demo of our code. In the folder *settings*, a collection of configuration files can be found. The block diagonal model used in our paper is represented through the configuration file *settings/gcn_block.exp*. To run a given experiment, execute our bash script as follows:

```
bash run-train.sh \[configuration\]
```

We advise that training can take up to several hours and require a significant amount of memory.

**Windows (local portable environment)**

The local `.runtime/python/python.exe` environment uses Python 3.7.9 and
TensorFlow 1.15.5; dependencies are pinned in `requirements-windows.txt`.
Run these commands from this directory in PowerShell:

```powershell
# Import the CSV export and run three training steps plus ranking evaluation.
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-train.ps1 -Settings settings/gcn_test_data_smoke.exp

# Default 100-step training run on the new data.
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-train.ps1
```

CSV files are converted automatically into `.runtime/datasets/Test_Data/`.
Both configurations evaluate ranking on validation/test data and write
checkpoints and metrics to separate subdirectories in `models/`.
The portable runtime is local and is not committed to the repository.

**Citation**

Please cite our paper if you use this code in your own work:

```
@inproceedings{schlichtkrull2018modeling,
  title={Modeling relational data with graph convolutional networks},
  author={Schlichtkrull, Michael and Kipf, Thomas N and Bloem, Peter and {van den Berg}, Rianne and Titov, Ivan and Welling, Max},
  booktitle={The Semantic Web: 15th International Conference, ESWC 2018, Heraklion, Crete, Greece, June 3--7, 2018, Proceedings 15},
  pages={593--607},
  year={2018},
  organization={Springer}
}
```
