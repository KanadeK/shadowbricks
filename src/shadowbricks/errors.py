class ShadowbricksError(Exception):
    """Base class for expected command-line failures."""


class InputError(ShadowbricksError):
    """An input file or option violates the public contract."""


class IncompatibleSilhouettesError(ShadowbricksError):
    """Two valid silhouettes cannot form the requested exact visual hull."""
