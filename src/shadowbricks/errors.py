class ShadowbricksError(Exception):
    """Base class for expected command-line failures."""


class InputError(ShadowbricksError):
    """An input file or option violates the public contract."""


class IncompatibleSilhouettesError(ShadowbricksError):
    """Two valid silhouettes cannot form the requested exact visual hull."""


class InventoryError(ShadowbricksError):
    """A finite brick inventory is malformed."""


class NoBuildPlanError(ShadowbricksError):
    """The planner proved that no exact cover satisfies the selected constraints."""


class SearchLimitError(ShadowbricksError):
    """The planner stopped before proving success or infeasibility."""


class VerificationError(ShadowbricksError):
    """A generated manifest does not satisfy the acceptance contract."""
