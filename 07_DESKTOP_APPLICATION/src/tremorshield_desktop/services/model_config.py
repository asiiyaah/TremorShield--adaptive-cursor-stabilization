"""Release-controlled model deployment configuration.

No deployment values are approved yet. Release engineering must populate this
single value only after repository, immutable revision, artifact names, trusted
SHA-256 digests, schema, version and dependency requirements are approved.
"""

from .ml_contract import ModelDeploymentConfig


MODEL_DEPLOYMENT_CONFIG: ModelDeploymentConfig | None = None
