from collections.abc import Mapping
from dataclasses import dataclass

from shadowbricks.errors import InventoryError


@dataclass(frozen=True, slots=True)
class BrickType:
    part: str
    width: int
    depth: int

    @property
    def area(self) -> int:
        return self.width * self.depth

    @property
    def orientations(self) -> tuple[tuple[int, int], ...]:
        if self.width == self.depth:
            return ((self.width, self.depth),)
        return ((self.width, self.depth), (self.depth, self.width))


CATALOG = (
    BrickType("3001.dat", 4, 2),
    BrickType("3002.dat", 3, 2),
    BrickType("3003.dat", 2, 2),
    BrickType("3010.dat", 4, 1),
    BrickType("3622.dat", 3, 1),
    BrickType("3004.dat", 2, 1),
    BrickType("3005.dat", 1, 1),
)

CATALOG_BY_PART = {brick.part: brick for brick in CATALOG}


def validate_inventory(inventory: Mapping[str, object] | None) -> dict[str, int] | None:
    if inventory is None:
        return None
    unknown = sorted(set(inventory) - set(CATALOG_BY_PART))
    if unknown:
        raise InventoryError(f"Unknown inventory part: {', '.join(unknown)}.")
    normalized: dict[str, int] = {}
    for part, count in inventory.items():
        if type(count) is not int or count < 0:
            raise InventoryError(
                f"Inventory count for '{part}' must be a non-negative integer; got {count!r}."
            )
        normalized[part] = count
    return normalized
