from __future__ import annotations

from typing import Protocol

import numpy as np


class TensorBackend(Protocol):
    name: str

    def randn(self, shape: tuple[int, ...], seed: int | None = None): ...
    def exp(self, x): ...
    def cumsum(self, x, axis: int): ...
    def to_device(self, array): ...


class CPUBackend:
    name = "cpu"

    def randn(self, shape: tuple[int, ...], seed: int | None = None):
        rng = np.random.default_rng(seed)
        return rng.normal(0.0, 1.0, size=shape)

    def exp(self, x):
        return np.exp(x)

    def cumsum(self, x, axis: int):
        return np.cumsum(x, axis=axis)

    def to_device(self, array):
        return np.asarray(array)


class TorchMPSBackend:
    name = "torch-mps"

    def __init__(self) -> None:
        import torch

        if not torch.backends.mps.is_available():
            raise RuntimeError("MPS backend unavailable")
        self.torch = torch
        self.device = torch.device("mps")

    def randn(self, shape: tuple[int, ...], seed: int | None = None):
        if seed is not None:
            self.torch.manual_seed(seed)
        return self.torch.randn(*shape, device=self.device)

    def exp(self, x):
        return self.torch.exp(x)

    def cumsum(self, x, axis: int):
        return self.torch.cumsum(x, dim=axis)

    def to_device(self, array):
        return self.torch.as_tensor(array, device=self.device)


def choose_backend(prefer_mps: bool = True) -> TensorBackend:
    if prefer_mps:
        try:
            return TorchMPSBackend()
        except Exception:
            pass
    return CPUBackend()
