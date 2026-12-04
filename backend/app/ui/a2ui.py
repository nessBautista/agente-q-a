from a2ui.catalog_transformers import (
    ComponentPruningTransformer,
    FunctionPruningTransformer,
)
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.schema import ProtocolVersion
from a2ui.inference_formats import DirectJsonFormatFactory
from a2ui.parser import A2uiPart, TextPart, to_message_dicts
from a2ui.processor import A2uiGenerator, CatalogConfig

# 1
VERSION = ProtocolVersion.V1_0
CATALOG = BasicCatalog(VERSION)
COMPONENTS = ["Text", "Card", "Column", "Row", "List", "Divider", "Button"]

# 2
GENERATOR = A2uiGenerator(
    [
        CatalogConfig(
            CATALOG,
            transformers=[
                ComponentPruningTransformer(COMPONENTS),
                FunctionPruningTransformer([]),
            ],
        )
    ],
    inference_format_factory=DirectJsonFormatFactory(
        allowed_messages=["createSurface"]
    ),
)

# 3
RENDERER = {VERSION.value: {"supportedCatalogIds": [CATALOG.catalog_id]}}


def instructions() -> str:
    return GENERATOR.create_processor(RENDERER).prompt_snippet


# 4
def parse(reply: str) -> tuple[str, list[dict]]:
    parts = GENERATOR.create_processor(RENDERER).parse_response(reply)
    text = " ".join(part.text for part in parts if isinstance(part, TextPart))
    messages = [
        message
        for part in parts
        if isinstance(part, A2uiPart)
        for message in to_message_dicts(part.a2ui)
    ]
    return text.strip(), messages
