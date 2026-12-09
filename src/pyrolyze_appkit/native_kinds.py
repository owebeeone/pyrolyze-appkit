"""Native controllers for the demo catalog kinds.

Each kind in ``_DEMO_KINDS`` of the manifest has setterless props, so core never
writes them. The AppKit engine creates one controller per native object; the
controller configures the object once, applies prop changes in a fixed order,
reads event payloads, and releases what it holds when the object is disposed.
Only ``native_host`` imports this module, and only on macOS.
"""

from datetime import datetime
import weakref

import AppKit
import objc
from Foundation import NSDate, NSNotificationCenter, NSObject, NSURL

from pyrolyze.api import MISSING

from ._proof_manifest import proof_specs


class AppKitBox(AppKit.NSBox):
    """An NSBox whose single Pyrolyze child fills the box's content view.

    The engine places a plain view's children with ``setSubviews_``; the box
    sends them to its content view and pins each child's edges to it, so the
    box takes its size from its child inside a row or column.
    """

    def setSubviews_(self, views):
        content = self.contentView()
        if content is None:
            objc.super(AppKitBox, self).setSubviews_(views)
            return
        views = list(views)
        if list(content.subviews()) == views:
            return
        content.setSubviews_(views)
        for view in views:
            view.setTranslatesAutoresizingMaskIntoConstraints_(False)
            AppKit.NSLayoutConstraint.activateConstraints_([
                view.leadingAnchor().constraintEqualToAnchor_(content.leadingAnchor()),
                view.trailingAnchor().constraintEqualToAnchor_(content.trailingAnchor()),
                view.topAnchor().constraintEqualToAnchor_(content.topAnchor()),
                view.bottomAnchor().constraintEqualToAnchor_(content.bottomAnchor()),
            ])


class _CodeTextView(AppKit.NSTextView):
    """A text view that paints full-width line backgrounds behind the text."""

    def drawViewBackgroundInRect_(self, rect):
        objc.super(_CodeTextView, self).drawViewBackgroundInRect_(rect)
        bands = getattr(self, 'pyrolyze_bands', None)
        if not bands:
            return
        width = self.bounds().size.width
        for top, bottom, color in bands():
            color.setFill()
            AppKit.NSBezierPath.fillRect_(((0, top), (width, max(bottom - top, 0))))


class _CodeHub(NSObject):
    """Delegate and scroll observer of one code view; routes to its dispatchers."""

    def textDidChange_(self, notification):
        self.deliver('on_edit', notification)

    def textViewDidChangeSelection_(self, notification):
        self.deliver('on_select_line', notification)

    def boundsDidChange_(self, notification):
        controller = self.controller()
        if controller is None:
            return
        line = controller.first_visible_line()
        if line == self.last_line:
            return
        self.last_line = line
        self.deliver('on_scroll', notification)

    @objc.python_method
    def deliver(self, name, notification):
        dispatch = self.dispatchers.get(name)
        if dispatch is not None:
            try:
                dispatch(notification)
            except Exception as error:
                self.report_failure(error)


def parse_color(text):
    """``#RRGGBB`` or ``#RRGGBBAA`` as an sRGB NSColor."""
    digits = text[1:] if isinstance(text, str) and text.startswith('#') else ''
    if len(digits) not in (6, 8) or any(c not in '0123456789abcdefABCDEF' for c in digits):
        raise ValueError(f'color must be #RRGGBB or #RRGGBBAA, not {text!r}')
    parts = [int(digits[i:i + 2], 16) / 255 for i in range(0, len(digits), 2)]
    if len(parts) == 3:
        parts.append(1.0)
    return AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(*parts)


def color_hex(color):
    """An NSColor as ``#RRGGBB`` in sRGB."""
    rgb = color.colorUsingColorSpace_(AppKit.NSColorSpace.sRGBColorSpace())
    if rgb is None:
        return '#000000'
    channels = (rgb.redComponent(), rgb.greenComponent(), rgb.blueComponent())
    return '#' + ''.join(f'{round(min(max(c, 0.0), 1.0) * 255):02X}' for c in channels)


def _utf16(text):
    return len(text.encode('utf-16-le')) // 2


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _strings(value):
    return isinstance(value, (tuple, list)) and all(isinstance(item, str) for item in value)


def _bands(value):
    return isinstance(value, (tuple, list)) and all(
        isinstance(band, (tuple, list)) and len(band) == 3
        and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in band[:2])
        and band[0] <= band[1] and isinstance(band[2], str)
        for band in value
    )


_CHECKS = {
    'str': lambda v: isinstance(v, str),
    'str | None': lambda v: v is None or isinstance(v, str),
    'bool': lambda v: isinstance(v, bool),
    'int': lambda v: isinstance(v, int) and not isinstance(v, bool),
    'int | None': lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool)),
    'float': _number,
    'float | None': lambda v: v is None or _number(v),
    'tuple[str, ...]': _strings,
    'tuple[tuple[int, int, str], ...]': _bands,
    'datetime | None': lambda v: v is None or isinstance(v, datetime),
}


class _Controller:
    """Applies one native object's props; subclasses list defaults and choices."""

    kind = ''
    defaults: dict = {}
    choices: dict = {}
    value_prop = None
    hub_events = frozenset()

    def __init__(self, native):
        self.native = native
        self.values = {}
        self.configure()
        self.apply(dict(self.defaults))

    @classmethod
    def validate(cls, props):
        annotations = cls._annotations()
        for name, value in props.items():
            if name not in cls.defaults or value is MISSING:
                continue
            if not _CHECKS[annotations[name]](value):
                raise TypeError(f'{cls.kind} {name} requires {annotations[name]}, not {type(value).__name__}')
            allowed = cls.choices.get(name)
            if allowed is not None and value not in allowed:
                raise ValueError(f'{cls.kind} {name} must be one of {sorted(allowed)}, not {value!r}')
            if name.endswith('color') and isinstance(value, str):
                parse_color(value)
            if name == 'highlights':
                for band in value:
                    parse_color(band[2])

    @classmethod
    def _annotations(cls):
        cached = cls.__dict__.get('_annotation_cache')
        if cached is None:
            cached = {name: prop.annotation.expr for name, prop in proof_specs()[cls.kind].props.items()}
            cls._annotation_cache = cached
        return cached

    def apply(self, changes):
        changes = {name: value for name, value in changes.items()
                   if name in self.defaults and value is not MISSING}
        if not changes:
            return
        self.validate(changes)
        self.values.update(changes)
        if 'enabled' in changes:
            self.native.setEnabled_(changes['enabled'])
        self.write(changes)

    def configure(self):
        pass

    def write(self, changes):
        raise NotImplementedError

    def payload(self, event, args):
        return (self.read(),)

    def read(self):
        raise NotImplementedError

    def connect(self, event, dispatch, report_failure):
        """Return the hub that delivers ``event``, or ``None`` for target and action."""
        return None

    def disconnect(self, event):
        pass

    def release(self):
        pass


class _BoxController(_Controller):
    kind = 'box'
    defaults = {'title': ''}

    def configure(self):
        self.native.setBoxType_(AppKit.NSBoxPrimary)

    def write(self, changes):
        title = self.values['title']
        self.native.setTitle_(title)
        self.native.setTitlePosition_(AppKit.NSAtTop if title else AppKit.NSNoTitle)


class _ParagraphController(_Controller):
    kind = 'paragraph'
    defaults = {'value': '', 'style': 'body', 'alignment': 'left', 'color': None, 'wrap_width': 0.0}
    choices = {
        'style': {'body', 'headline', 'title', 'large_title', 'caption', 'monospaced', 'display'},
        'alignment': {'left', 'center', 'right'},
    }

    def configure(self):
        native = self.native
        native.setEditable_(False)
        native.setSelectable_(False)
        native.setBezeled_(False)
        native.setDrawsBackground_(False)
        native.setUsesSingleLineMode_(False)
        native.cell().setWraps_(True)
        native.setLineBreakMode_(AppKit.NSLineBreakByWordWrapping)

    def write(self, changes):
        native = self.native
        if 'style' in changes:
            native.setFont_(_font(changes['style']))
        if 'alignment' in changes:
            native.setAlignment_({'left': AppKit.NSTextAlignmentLeft, 'center': AppKit.NSTextAlignmentCenter,
                                  'right': AppKit.NSTextAlignmentRight}[changes['alignment']])
        if 'color' in changes:
            color = changes['color']
            native.setTextColor_(AppKit.NSColor.labelColor() if color is None else parse_color(color))
        if 'wrap_width' in changes:
            native.setPreferredMaxLayoutWidth_(float(changes['wrap_width']))
        if 'value' in changes and native.stringValue() != changes['value']:
            native.setStringValue_(changes['value'])


def _font(style):
    if style == 'monospaced':
        return AppKit.NSFont.monospacedSystemFontOfSize_weight_(13, AppKit.NSFontWeightRegular)
    if style == 'display':
        return AppKit.NSFont.monospacedSystemFontOfSize_weight_(26, AppKit.NSFontWeightMedium)
    text_style = {'body': AppKit.NSFontTextStyleBody, 'headline': AppKit.NSFontTextStyleHeadline,
                  'title': AppKit.NSFontTextStyleTitle2, 'large_title': AppKit.NSFontTextStyleLargeTitle,
                  'caption': AppKit.NSFontTextStyleCaption1}[style]
    return AppKit.NSFont.preferredFontForTextStyle_options_(text_style, {})


class _ProgressController(_Controller):
    kind = 'progress'
    defaults = {'style': 'bar', 'max_value': 100.0, 'value': None}
    choices = {'style': {'bar', 'spinner'}}

    def configure(self):
        self.native.setMinValue_(0)
        self.native.setDisplayedWhenStopped_(True)

    def write(self, changes):
        native = self.native
        if 'style' in changes:
            native.setStyle_(AppKit.NSProgressIndicatorStyleSpinning if changes['style'] == 'spinner'
                             else AppKit.NSProgressIndicatorStyleBar)
        if 'max_value' in changes:
            native.setMaxValue_(float(changes['max_value']))
        value = self.values['value']
        if value is None:
            native.setIndeterminate_(True)
            native.startAnimation_(None)
        else:
            native.stopAnimation_(None)
            native.setIndeterminate_(False)
            native.setDoubleValue_(float(value))

    def release(self):
        self.native.stopAnimation_(None)


class _PopupController(_Controller):
    kind = 'popup'
    defaults = {'items': (), 'selected': None, 'enabled': True}
    value_prop = 'selected'

    @classmethod
    def validate(cls, props):
        super().validate(props)
        items = props.get('items', MISSING)
        if items is not MISSING and len(set(items)) != len(items):
            raise ValueError('popup items must have unique titles')

    def write(self, changes):
        native = self.native
        items = list(self.values['items'])
        if 'items' in changes and list(native.itemTitles()) != items:
            native.removeAllItems()
            native.addItemsWithTitles_(items)
        selected = self.values['selected']
        if native.titleOfSelectedItem() != selected:
            if selected in items:
                native.selectItemWithTitle_(selected)
            else:
                native.selectItemAtIndex_(-1)

    def read(self):
        title = self.native.titleOfSelectedItem()
        return '' if title is None else str(title)


class _SegmentedController(_Controller):
    kind = 'segmented'
    defaults = {'labels': (), 'selected': None, 'enabled': True}
    value_prop = 'selected'

    def configure(self):
        self.native.setTrackingMode_(AppKit.NSSegmentSwitchTrackingSelectOne)

    def write(self, changes):
        native = self.native
        labels = self.values['labels']
        if 'labels' in changes:
            native.setSegmentCount_(len(labels))
            for index, label in enumerate(labels):
                if native.labelForSegment_(index) != label:
                    native.setLabel_forSegment_(label, index)
        selected = self.values['selected']
        target = selected if selected is not None and 0 <= selected < len(labels) else -1
        if native.selectedSegment() != target:
            native.setSelectedSegment_(target)

    def read(self):
        return int(self.native.selectedSegment())


class _SwitchController(_Controller):
    kind = 'switch'
    defaults = {'checked': False, 'enabled': True}
    value_prop = 'checked'

    def write(self, changes):
        state = AppKit.NSControlStateValueOn if self.values['checked'] else AppKit.NSControlStateValueOff
        if self.native.state() != state:
            self.native.setState_(state)

    def read(self):
        return self.native.state() == AppKit.NSControlStateValueOn


class _RangeController(_Controller):
    """Shared value writes of slider, stepper and level: bounds first, then value."""

    value_prop = 'value'

    def write(self, changes):
        native = self.native
        if 'min_value' in changes:
            native.setMinValue_(float(changes['min_value']))
        if 'max_value' in changes:
            native.setMaxValue_(float(changes['max_value']))
        self.write_options(changes)
        value = float(self.values['value'])
        if native.doubleValue() != value:
            native.setDoubleValue_(value)

    def write_options(self, changes):
        pass

    def read(self):
        return float(self.native.doubleValue())


class _SliderController(_RangeController):
    kind = 'slider'
    defaults = {'min_value': 0.0, 'max_value': 100.0, 'circular': False, 'vertical': False,
                'tick_marks': 0, 'snap': False, 'value': 0.0, 'enabled': True}

    def configure(self):
        self.native.setContinuous_(True)

    def write_options(self, changes):
        native = self.native
        if 'circular' in changes:
            native.setSliderType_(AppKit.NSSliderTypeCircular if changes['circular'] else AppKit.NSSliderTypeLinear)
        if 'vertical' in changes:
            native.setVertical_(changes['vertical'])
        if 'tick_marks' in changes:
            native.setNumberOfTickMarks_(changes['tick_marks'])
        if 'snap' in changes:
            native.setAllowsTickMarkValuesOnly_(changes['snap'])


class _StepperController(_RangeController):
    kind = 'stepper'
    defaults = {'min_value': 0.0, 'max_value': 100.0, 'increment': 1.0, 'wraps': False, 'value': 0.0,
                'enabled': True}

    def configure(self):
        self.native.setAutorepeat_(True)

    def write_options(self, changes):
        if 'increment' in changes:
            self.native.setIncrement_(float(changes['increment']))
        if 'wraps' in changes:
            self.native.setValueWraps_(changes['wraps'])


class _LevelController(_RangeController):
    kind = 'level'
    defaults = {'min_value': 0.0, 'max_value': 5.0, 'warning': None, 'critical': None, 'style': 'continuous',
                'editable': False, 'tick_marks': 0, 'value': 0.0}
    choices = {'style': {'continuous', 'discrete', 'relevancy', 'rating'}}

    def write_options(self, changes):
        native = self.native
        if 'style' in changes:
            native.setLevelIndicatorStyle_({
                'continuous': AppKit.NSLevelIndicatorStyleContinuousCapacity,
                'discrete': AppKit.NSLevelIndicatorStyleDiscreteCapacity,
                'relevancy': AppKit.NSLevelIndicatorStyleRelevancy,
                'rating': AppKit.NSLevelIndicatorStyleRating,
            }[changes['style']])
        if 'warning' in changes:
            native.setWarningValue_(0.0 if changes['warning'] is None else float(changes['warning']))
        if 'critical' in changes:
            native.setCriticalValue_(0.0 if changes['critical'] is None else float(changes['critical']))
        if 'editable' in changes:
            native.setEditable_(changes['editable'])
        if 'tick_marks' in changes:
            native.setNumberOfTickMarks_(changes['tick_marks'])


_DATE_ELEMENTS = {
    'date': lambda: AppKit.NSDatePickerElementFlagYearMonthDay,
    'time': lambda: AppKit.NSDatePickerElementFlagHourMinuteSecond,
    'datetime': lambda: AppKit.NSDatePickerElementFlagYearMonthDay | AppKit.NSDatePickerElementFlagHourMinuteSecond,
}


class _DatePickerController(_Controller):
    kind = 'date_picker'
    defaults = {'style': 'stepper', 'elements': 'datetime', 'value': None, 'enabled': True}
    choices = {'style': {'stepper', 'textual', 'graphical'}, 'elements': set(_DATE_ELEMENTS)}
    value_prop = 'value'

    def write(self, changes):
        native = self.native
        if 'style' in changes:
            native.setDatePickerStyle_({
                'stepper': AppKit.NSDatePickerStyleTextFieldAndStepper,
                'textual': AppKit.NSDatePickerStyleTextField,
                'graphical': AppKit.NSDatePickerStyleClockAndCalendar,
            }[changes['style']])
        if 'elements' in changes:
            native.setDatePickerElements_(_DATE_ELEMENTS[changes['elements']]())
        value = self.values['value']
        if value is not None and abs(native.dateValue().timeIntervalSince1970() - value.timestamp()) > 1e-3:
            native.setDateValue_(NSDate.dateWithTimeIntervalSince1970_(value.timestamp()))

    def read(self):
        return datetime.fromtimestamp(self.native.dateValue().timeIntervalSince1970())


class _ColorWellController(_Controller):
    kind = 'color_well'
    defaults = {'style': 'default', 'color': '#000000', 'enabled': True}
    choices = {'style': {'default', 'minimal', 'expanded'}}
    value_prop = 'color'

    def write(self, changes):
        native = self.native
        if 'style' in changes and native.respondsToSelector_('setColorWellStyle:'):
            native.setColorWellStyle_({'default': 0, 'minimal': 1, 'expanded': 2}[changes['style']])
        color = self.values['color'].upper()
        if color_hex(native.color()) != color[:7]:
            native.setColor_(parse_color(color))

    def read(self):
        return color_hex(self.native.color())

    def release(self):
        self.native.deactivate()


class _PathController(_Controller):
    kind = 'path_control'
    defaults = {'style': 'standard', 'path': '', 'enabled': True}
    choices = {'style': {'standard', 'popup'}}
    value_prop = 'path'

    def write(self, changes):
        native = self.native
        if 'style' in changes:
            native.setPathStyle_(AppKit.NSPathStylePopUp if changes['style'] == 'popup'
                                 else AppKit.NSPathStyleStandard)
        path = self.values['path']
        if self._current() != path:
            native.setURL_(NSURL.fileURLWithPath_(path) if path else None)

    def _current(self):
        url = self.native.URL()
        return '' if url is None else str(url.path())

    def read(self):
        item = self.native.clickedPathItem()
        url = None if item is None else item.URL()
        return self._current() if url is None else str(url.path())


class _TokenController(_Controller):
    kind = 'token_field'
    defaults = {'placeholder': '', 'tokens': (), 'enabled': True}
    value_prop = 'tokens'

    def configure(self):
        self.native.cell().setSendsActionOnEndEditing_(True)

    def write(self, changes):
        native = self.native
        if 'placeholder' in changes:
            native.setPlaceholderString_(changes['placeholder'])
        tokens = tuple(self.values['tokens'])
        if self.read() != tokens:
            native.setObjectValue_(list(tokens))

    def read(self):
        value = self.native.objectValue()
        if value is None:
            return ()
        if isinstance(value, str):
            return tuple(part.strip() for part in value.split(',') if part.strip())
        return tuple(str(token) for token in value)


class _CodeViewController(_Controller):
    kind = 'code_view'
    defaults = {'font_size': 12.0, 'editable': True, 'value': '', 'highlights': (), 'top_line': None}
    value_prop = 'value'
    hub_events = frozenset({'on_edit', 'on_scroll', 'on_select_line'})

    def configure(self):
        scroll = self.native
        scroll.setHasVerticalScroller_(True)
        scroll.setHasHorizontalScroller_(True)
        scroll.setBorderType_(AppKit.NSBezelBorder)
        size = scroll.contentSize()
        text = _CodeTextView.alloc().initWithFrame_(((0, 0), (size.width, size.height)))
        text.setMinSize_((0, size.height))
        text.setMaxSize_((1e7, 1e7))
        text.setVerticallyResizable_(True)
        text.setHorizontallyResizable_(True)
        text.setAutoresizingMask_(AppKit.NSViewWidthSizable)
        text.textContainer().setContainerSize_((1e7, 1e7))
        text.textContainer().setWidthTracksTextView_(False)
        text.setRichText_(False)
        text.setAllowsUndo_(True)
        for setter in ('setAutomaticQuoteSubstitutionEnabled_', 'setAutomaticDashSubstitutionEnabled_',
                       'setAutomaticTextReplacementEnabled_', 'setContinuousSpellCheckingEnabled_',
                       'setAutomaticSpellingCorrectionEnabled_', 'setSmartInsertDeleteEnabled_'):
            getattr(text, setter)(False)
        owner = weakref.ref(self)
        text.pyrolyze_bands = lambda: [] if owner() is None else owner().bands()
        scroll.setDocumentView_(text)
        self.text = text
        self._colors = {}
        hub = _CodeHub.alloc().init()
        hub.controller = owner
        hub.dispatchers = {}
        hub.last_line = 0
        hub.report_failure = lambda error: None
        self.hub = hub
        text.setDelegate_(hub)
        clip = scroll.contentView()
        clip.setPostsBoundsChangedNotifications_(True)
        NSNotificationCenter.defaultCenter().addObserver_selector_name_object_(
            hub, 'boundsDidChange:', AppKit.NSViewBoundsDidChangeNotification, clip)

    def write(self, changes):
        text = self.text
        if 'font_size' in changes:
            self.font = AppKit.NSFont.monospacedSystemFontOfSize_weight_(float(changes['font_size']),
                                                                         AppKit.NSFontWeightRegular)
            text.setFont_(self.font)
            text.setTypingAttributes_({AppKit.NSFontAttributeName: self.font})
        if 'value' in changes:
            self._replace(changes['value'])
        if 'editable' in changes:
            text.setEditable_(changes['editable'])
        if 'highlights' in changes:
            self._colors = {band[2]: parse_color(band[2]) for band in changes['highlights']}
            text.setNeedsDisplay_(True)
        if 'top_line' in changes and changes['top_line'] is not None:
            self.scroll_to_line(changes['top_line'])
            self.hub.last_line = self.first_visible_line()

    def _replace(self, value):
        text = self.text
        current = str(text.string())
        if current == value:
            return
        # Replace only the differing middle, as one undoable edit.
        prefix = 0
        limit = min(len(current), len(value))
        while prefix < limit and current[prefix] == value[prefix]:
            prefix += 1
        suffix = 0
        while (suffix < limit - prefix
               and current[len(current) - 1 - suffix] == value[len(value) - 1 - suffix]):
            suffix += 1
        start = _utf16(current[:prefix])
        length = _utf16(current[prefix:len(current) - suffix])
        replacement = value[prefix:len(value) - suffix]
        if text.isEditable() and text.shouldChangeTextInRange_replacementString_((start, length), replacement):
            attributed = AppKit.NSAttributedString.alloc().initWithString_attributes_(
                replacement, {AppKit.NSFontAttributeName: self.font})
            text.textStorage().replaceCharactersInRange_withAttributedString_((start, length), attributed)
            text.didChangeText()
        else:
            selection = text.selectedRange()
            text.setString_(value)
            text.setFont_(self.font)
            end = _utf16(value)
            location = min(selection.location, end)
            text.setSelectedRange_((location, 0))

    def _line_starts(self):
        starts = [0]
        offset = 0
        for line in str(self.text.string()).split('\n'):
            offset += _utf16(line) + 1
            starts.append(offset)
        return starts[:-1]

    def _line_top(self, line, starts):
        text = self.text
        layout = text.layoutManager()
        container = text.textContainer()
        inset = text.textContainerInset().height
        layout.ensureLayoutForTextContainer_(container)
        length = text.string().length()
        if line < len(starts) and starts[line] < length:
            glyph = layout.glyphIndexForCharacterAtIndex_(starts[line])
            rect, _ = layout.lineFragmentRectForGlyphAtIndex_effectiveRange_(glyph, None)
            return rect.origin.y + inset
        extra = layout.extraLineFragmentRect()
        if line < len(starts) and extra.size.height > 0:
            return extra.origin.y + inset
        used = layout.usedRectForTextContainer_(container)
        return used.origin.y + used.size.height + inset

    def bands(self):
        starts = self._line_starts()
        bands = []
        for first, end, color in self.values['highlights']:
            top = self._line_top(first, starts)
            if first == end:
                bands.append((top - 1, top + 1, self._colors[color]))
            else:
                bands.append((top, self._line_top(end, starts), self._colors[color]))
        return bands

    def scroll_to_line(self, line):
        starts = self._line_starts()
        line = min(line, len(starts) - 1)
        y = self._line_top(line, starts) - self.text.textContainerInset().height
        clip = self.native.contentView()
        clip.scrollToPoint_((clip.bounds().origin.x, y))
        self.native.reflectScrolledClipView_(clip)

    def first_visible_line(self):
        text = self.text
        layout = text.layoutManager()
        visible = text.visibleRect()
        inset = text.textContainerInset().height
        if text.string().length() == 0:
            return 0
        glyph = layout.glyphIndexForPoint_inTextContainer_((0, visible.origin.y - inset + 1),
                                                          text.textContainer())
        index = layout.characterIndexForGlyphAtIndex_(glyph)
        return text.string().substringToIndex_(index).count('\n')

    def selected_line(self):
        location = self.text.selectedRange().location
        return self.text.string().substringToIndex_(min(location, self.text.string().length())).count('\n')

    def payload(self, event, args):
        if event == 'on_edit':
            return (str(self.text.string()),)
        if event == 'on_scroll':
            return (self.first_visible_line(),)
        return (self.selected_line(),)

    def connect(self, event, dispatch, report_failure):
        self.hub.dispatchers[event] = dispatch
        self.hub.report_failure = report_failure
        return self.hub

    def disconnect(self, event):
        self.hub.dispatchers.pop(event, None)

    def release(self):
        self.hub.dispatchers.clear()
        NSNotificationCenter.defaultCenter().removeObserver_(self.hub)
        if self.text.delegate() == self.hub:
            self.text.setDelegate_(None)
        self.text.pyrolyze_bands = None


KIND_CONTROLLERS = {
    controller.kind: controller
    for controller in (
        _BoxController, _ParagraphController, _ProgressController, _PopupController, _SegmentedController,
        _SwitchController, _SliderController, _StepperController, _LevelController, _DatePickerController,
        _ColorWellController, _PathController, _TokenController, _CodeViewController,
    )
}
