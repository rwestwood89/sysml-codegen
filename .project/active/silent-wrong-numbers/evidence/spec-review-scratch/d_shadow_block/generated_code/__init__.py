from simkit.core.registry_builder import create_registry
from simkit.core.pipeline_registry import PipelineModuleRegistry

from generated_code.modules.dsb.twice import TwiceModule
from generated_code.modules.dsb.h.inner.x import xModule

from generated_code.schemas.dsb_params import DsbParams as DsbParams

from generated_code.primitives import Float


def create_generated_code_registry() -> PipelineModuleRegistry:
    """Create registry for all modules using auto-introspection.

    Pure auto-registration pattern:
    - All modules (single-output and multi-output) use create_registry()
    - TEAx introspection handles RootModel[T] and BaseModel fields correctly

    ADR-003: Uses module_type_override to register modules with namespaced
    module types (e.g., "fusionphysics_powerbalance.AlphaNeutronSplitModule")
    while keeping Python class names unchanged (e.g., "AlphaNeutronSplitModule").
    """
    return create_registry(
        [            TwiceModule,            xModule,        ],
        module_type_override={            TwiceModule: "dsb.TwiceModule",            xModule: "dsb.h.inner.xModule",        },
    )


# Custom schema types for TEAx pipeline registration
# Use with: execute_pipeline(..., custom_schema_types=CUSTOM_SCHEMA_TYPES)
CUSTOM_SCHEMA_TYPES = [    DsbParams,    Float,]
