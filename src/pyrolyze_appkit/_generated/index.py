"""Role-keyed name-only index, independent of native class identity."""
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True, slots=True)
class DefinitionEntry:
    module_name: str
    class_name: str
    public_name: str
    family: str

GENERATION = 'fa5f6908bcc143850e12647b80b8b945ff26e4735abe178052f2d2b8259544ca'
MAXIMUM_KINDS = 2
ROOT_MODULE = 'AppKit'
ENTRIES = MappingProxyType({
    'button': DefinitionEntry('family_627574746f6e73_0000', 'AppKitA1UiLibrary', 'button', 'buttons'),
    'toggle': DefinitionEntry('family_627574746f6e73_0000', 'AppKitA1UiLibrary', 'toggle', 'buttons'),
    'popup': DefinitionEntry('family_63686f69636573_0000', 'AppKitA1UiLibrary', 'popup', 'choices'),
    'segmented': DefinitionEntry('family_63686f69636573_0000', 'AppKitA1UiLibrary', 'segmented', 'choices'),
    'switch': DefinitionEntry('family_63686f69636573_0001', 'AppKitA1UiLibrary', 'switch', 'choices'),
    'box': DefinitionEntry('family_636f6e7461696e657273_0000', 'AppKitA1UiLibrary', 'box', 'containers'),
    'paragraph': DefinitionEntry('family_646973706c6179_0000', 'AppKitA1UiLibrary', 'paragraph', 'display'),
    'progress': DefinitionEntry('family_646973706c6179_0000', 'AppKitA1UiLibrary', 'progress', 'display'),
    'code_view': DefinitionEntry('family_656469746f7273_0000', 'AppKitA1UiLibrary', 'code_view', 'editors'),
    'column': DefinitionEntry('family_6c61796f757473_0000', 'AppKitA1UiLibrary', 'column', 'layouts'),
    'grid': DefinitionEntry('family_6c61796f757473_0000', 'AppKitA1UiLibrary', 'grid', 'layouts'),
    'row': DefinitionEntry('family_6c61796f757473_0001', 'AppKitA1UiLibrary', 'row', 'layouts'),
    'view': DefinitionEntry('family_6c61796f757473_0001', 'AppKitA1UiLibrary', 'view', 'layouts'),
    'color_well': DefinitionEntry('family_7069636b657273_0000', 'AppKitA1UiLibrary', 'color_well', 'pickers'),
    'date_picker': DefinitionEntry('family_7069636b657273_0000', 'AppKitA1UiLibrary', 'date_picker', 'pickers'),
    'path_control': DefinitionEntry('family_7069636b657273_0001', 'AppKitA1UiLibrary', 'path_control', 'pickers'),
    'token_field': DefinitionEntry('family_7069636b657273_0001', 'AppKitA1UiLibrary', 'token_field', 'pickers'),
    'label': DefinitionEntry('family_74657874_0000', 'AppKitA1UiLibrary', 'label', 'text'),
    'text': DefinitionEntry('family_74657874_0000', 'AppKitA1UiLibrary', 'text', 'text'),
    'level': DefinitionEntry('family_76616c756573_0000', 'AppKitA1UiLibrary', 'level', 'values'),
    'slider': DefinitionEntry('family_76616c756573_0000', 'AppKitA1UiLibrary', 'slider', 'values'),
    'stepper': DefinitionEntry('family_76616c756573_0001', 'AppKitA1UiLibrary', 'stepper', 'values'),
})
