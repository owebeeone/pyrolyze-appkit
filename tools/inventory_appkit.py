"""Offline public SDK inventory. Never imported by the runtime backend."""

import json
from pathlib import Path
import platform
import re
import subprocess
import sys


def inventory():
    import AppKit
    import objc

    sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
    headers = sdk / 'System/Library/Frameworks/AppKit.framework/Headers'
    declarations = {}
    interfaces = 0
    categories = 0
    for header in sorted(headers.glob('*.h')):
        source = re.sub(r'/\*.*?\*/|//[^\n]*', '', header.read_text(), flags=re.S)
        for match in re.finditer(r'@interface\s+([^\n{]+)', source):
            interfaces += 1
            declaration = match.group(1).strip()
            if re.match(r'\w+\s*\(', declaration):
                categories += 1
                continue
            parsed = re.match(r'(\w+)\s*(?:<[^>]*>\s*)?:\s*(\w+)', declaration)
            if parsed is None:
                raise ValueError(f'Unclassified interface in {header.name}: {declaration}')
            name, parent = parsed.groups()
            previous = declarations.get(name)
            if previous is not None and previous['superclass'] != parent:
                raise ValueError(f'Conflicting declaration of {name}')
            declarations[name] = {'superclass': parent, 'header': header.name}
    if not declarations:
        raise ValueError('No public AppKit headers found')
    classes = []
    for name, declaration in sorted(declarations.items()):
        native = getattr(AppKit, name, None)
        available = isinstance(native, objc.objc_class)
        if not available:
            classification, reason = 'unavailable', 'SDK declaration does not resolve through PyObjC'
        elif name in {'NSView', 'NSStackView', 'NSButton', 'NSTextField'}:
            classification, reason = 'mounted node', 'Curated A1 descriptor target'
        elif name in {'NSWindow', 'NSApplication'}:
            classification, reason = 'host/infrastructure', 'Host-owned, not an engine-mounted element'
        else:
            classification, reason = 'unsupported', 'Outside the five-class milestone; availability is not mount admission'
        classes.append({'name': name, **declaration, 'available': available,
                        'classification': classification, 'reason': reason,
                        'view': available and issubclass(native, AppKit.NSView),
                        'window': available and issubclass(native, AppKit.NSWindow)})
    return {
        'environment': {'python': platform.python_version(), 'macos': platform.mac_ver()[0],
                        'architecture': platform.machine(), 'pyobjc': objc.__version__,
                        'sdk': subprocess.check_output(['xcrun', '--show-sdk-version'], text=True).strip()},
        'counts': {'public_classes': len(classes), 'available': sum(c['available'] for c in classes),
                   'view_family': sum(c['view'] for c in classes),
                   'window_family': sum(c['window'] for c in classes),
                   'interface_declarations': interfaces, 'categories': categories},
        'classes': classes,
    }


if __name__ == '__main__':
    json.dump(inventory(), sys.stdout, indent=2)
    print()
