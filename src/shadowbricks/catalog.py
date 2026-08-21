from dataclasses import dataclass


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
