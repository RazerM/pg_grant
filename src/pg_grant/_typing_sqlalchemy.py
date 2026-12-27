from typing import Any, TypeAlias

from sqlalchemy import Executable, TableClause
from sqlalchemy import Sequence as SequenceType
from sqlalchemy.orm import Mapper

ExecutableType: TypeAlias = Executable
TableTarget: TypeAlias = TableClause | type[Any] | Mapper[Any]

AnyTarget: TypeAlias = TableTarget | SequenceType | str | int
ArgTypesInput: TypeAlias = list[str] | tuple[str, ...]

__all__ = (
    "AnyTarget",
    "ArgTypesInput",
    "ExecutableType",
    "SequenceType",
    "TableTarget",
)
