"""Building blocks for *future* shallow heads trained on frozen embeddings (nothing is trained here).

Intended flow (HEAR-style "frozen embedding + shallow MLP"):
    table = EmbeddingTable.load("cache/esc50_mn01.npz")
    train, test = fold_split(table, test_fold=1)
    norm = Standardizer.fit(train.embeddings)
    head = build_head(TaskSpec("esc50", TaskType.SCENE, n_outputs=50), in_dim=table.embeddings.shape[1])
    ds = EmbeddingDataset(norm(train.embeddings), train.labels)
    ... user-written training loop with spec.loss() ...

Task types:
  TAGGING  (audio tagging, multi-label)      -> sigmoid outputs, BCEWithLogitsLoss
  SCENE    (acoustic scene classification)   -> softmax outputs, CrossEntropyLoss
  ANOMALY  (anomalous sound detection)       -> autoencoder on normal-only embeddings,
                                                anomaly score = reconstruction MSE
"""
from .base import (EmbeddingAutoencoderHead, EmbeddingDataset, MLPHead, Standardizer, TaskSpec, TaskType,
                   build_head, fold_split)

__all__ = ["EmbeddingAutoencoderHead", "EmbeddingDataset", "MLPHead", "Standardizer", "TaskSpec", "TaskType",
           "build_head", "fold_split"]
