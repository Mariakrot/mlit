from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union


@dataclass(frozen=True)
class Var:
    name: str
    _hash: Optional[int] = field(default=None, init=False, compare=False, repr=False)

    def __str__(self) -> str:
        return self.name

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(("Var", self.name)))
        return self._hash


@dataclass(frozen=True)
class Not:
    arg: "Formula"
    _hash: Optional[int] = field(default=None, init=False, compare=False, repr=False)

    def __str__(self) -> str:
        if isinstance(self.arg, (Var, Not)):
            return f"¬{self.arg}"
        return f"¬({self.arg})"

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(("Not", self.arg)))
        return self._hash


@dataclass(frozen=True)
class Impl:
    left: "Formula"
    right: "Formula"
    _hash: Optional[int] = field(default=None, init=False, compare=False, repr=False)

    def __str__(self) -> str:
        return f"({self.left} → {self.right})"

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(("Impl", self.left, self.right)))
        return self._hash


@dataclass(frozen=True)
class And:
    left: "Formula"
    right: "Formula"
    _hash: Optional[int] = field(default=None, init=False, compare=False, repr=False)

    def __str__(self) -> str:
        return f"({self.left} ∧ {self.right})"

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(("And", self.left, self.right)))
        return self._hash


@dataclass(frozen=True)
class Or:
    left: "Formula"
    right: "Formula"
    _hash: Optional[int] = field(default=None, init=False, compare=False, repr=False)

    def __str__(self) -> str:
        return f"({self.left} ∨ {self.right})"

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(("Or", self.left, self.right)))
        return self._hash


Formula = Union[Var, Not, Impl, And, Or]
