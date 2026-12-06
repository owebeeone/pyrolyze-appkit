"""Role-keyed name-only index, independent of native class identity."""
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True, slots=True)
class DefinitionEntry:
    module_name: str
    class_name: str
    public_name: str
    family: str

GENERATION = '1ca2d431fa012d57ab23bd4b4a7daaa708b9935a823ae2f4ccf7d3bedf36ac89'
MAXIMUM_KINDS = 2
ROOT_MODULE = 'AppKit'
ENTRIES = MappingProxyType({
    'button': DefinitionEntry('family_627574746f6e73_0000', 'AppKitA1UiLibrary', 'button', 'buttons'),
    'toggle': DefinitionEntry('family_627574746f6e73_0000', 'AppKitA1UiLibrary', 'toggle', 'buttons'),
    'column': DefinitionEntry('family_6c61796f757473_0000', 'AppKitA1UiLibrary', 'column', 'layouts'),
    'row': DefinitionEntry('family_6c61796f757473_0000', 'AppKitA1UiLibrary', 'row', 'layouts'),
    'view': DefinitionEntry('family_6c61796f757473_0001', 'AppKitA1UiLibrary', 'view', 'layouts'),
    'label': DefinitionEntry('family_74657874_0000', 'AppKitA1UiLibrary', 'label', 'text'),
    'text': DefinitionEntry('family_74657874_0000', 'AppKitA1UiLibrary', 'text', 'text'),
})
