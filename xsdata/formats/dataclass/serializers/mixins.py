from typing import Any
from typing import Dict
from typing import Generator
from typing import List
from typing import Optional
from typing import TextIO
from typing import Tuple
from xml.etree.ElementTree import QName
from xml.sax.handler import ContentHandler

from xsdata.exceptions import XmlWriterError
from xsdata.formats.converter import converter
from xsdata.formats.dataclass.serializers.config import SerializerConfig
from xsdata.models.enums import DataType
from xsdata.models.enums import Namespace
from xsdata.models.enums import QNames
from xsdata.utils.constants import EMPTY_MAP
from xsdata.utils.namespaces import generate_prefix
from xsdata.utils.namespaces import prefix_exists
from xsdata.utils.namespaces import split_qname

XSI_NIL = (Namespace.XSI.uri, "nil")


class XmlWriterEvent:
    START = "start"
    ATTR = "attr"
    DATA = "data"
    END = "end"


class XmlWriter:
    """
    A consistency wrapper for sax content handlers.

    - Implements a custom sax-like event api with separate start
      element/attribute events.
    - Buffers events until all content has been received or a child
      element is starting in order to build the current element's
      namespace context correctly.
    - Prepares values for serialization.

    :param config: Configuration instance
    :param output: Output text stream
    :param ns_map: User defined namespace prefix-URI map
    """
    __slots__ = ('config', 'output', 'ns_map', 'handler', 'in_tail', 'tail',
        'attrs', 'ns_context', 'pending_tag', 'pending_prefixes')

    def __init__(self, config: SerializerConfig, output: TextIO, ns_map: Dict):
        self.config = config
        self.output = output
        self.ns_map = ns_map
        self.handler = config.handler(output, config)
        self.in_tail = False
        self.tail = None
        self.attrs = {}
        self.ns_context = []
        self.pending_tag = None
        self.pending_prefixes = []

    def write(self, events: Generator):
        for event in events:
            if event[0] == XmlWriterEvent.START:
                self.start_tag(event[1])
            elif event[0] == XmlWriterEvent.ATTR:
                self.add_attribute(event[1], event[2])
            elif event[0] == XmlWriterEvent.DATA:
                self.set_data(event[1])
            elif event[0] == XmlWriterEvent.END:
                self.end_tag(event[1])

    def start_document(self):
        self.handler.startDocument()

    def start_tag(self, qname: str):
        self.flush_start()
        self.pending_tag = qname
        self.attrs = {}
        self.ns_context.append({})
        self.reset_default_namespace()

    def add_attribute(self, key: str, value: Any, check_pending: bool=True):
        if check_pending and self.pending_tag is None:
            raise XmlWriterError("No element is pending start")

        if self.is_xsi_type(key, value):
            uri, local = QNames.XSI_TYPE
        else:
            uri, local = split_qname(key)

        if uri:
            self.add_namespace(uri)

        value = self.encode_data(value)
        self.attrs[(uri, local)] = value

    def add_namespace(self, uri: Optional[str]):
        if not uri or uri in self.ns_context[-1].values():
            return

        prefix = prefix_exists(uri, self.ns_map)
        if prefix is None:
            prefix = generate_prefix(uri, self.ns_map)
            self.ns_map[prefix] = uri

        self.ns_context[-1][prefix] = uri

    def set_data(self, data: Any):
        if self.in_tail:
            self.tail = self.encode_data(data)
            return

        self.flush_start()
        text = self.encode_data(data)
        if text is not None:
            self.handler.characters(text)
            self.in_tail = True

    def end_tag(self, qname: str):
        self.flush_start(False)
        self.handler.endElementNS(split_qname(qname), None)

        if self.tail is not None:
            self.handler.characters(self.tail)
            self.tail = None

        self.start_namespaces()
        self.ns_context.pop()
        self.in_tail = False

    def flush_start(self, is_nil: bool=True):
        if self.pending_tag is None:
            return

        if not is_nil and XSI_NIL in self.attrs:
            self.attrs.pop(XSI_NIL)

        self.start_namespaces()
        uri, local = split_qname(self.pending_tag)
        if uri:
            self.add_namespace(uri)

        self.handler.startElementNS((uri, local), None, self.attrs)
        self.pending_tag = None
        self.attrs = {}

    def start_namespaces(self):
        if not self.ns_context:
            return

        current = self.ns_context[-1]
        for prefix, uri in current.items():
            self.handler.startPrefixMapping(prefix, uri)
            self.pending_prefixes.append(prefix)

    def reset_default_namespace(self):
        if "" in self.ns_map and ":" not in self.pending_tag:
            self.ns_context[-1][""] = self.ns_map[""]

    @classmethod
    def is_xsi_type(cls, key: str, value: Any) -> bool:
        if not isinstance(value, str):
            return False

        if key == QNames.XSI_TYPE[1]:
            return True

        if ":" in key:
            prefix, local = key.split(":")
            return prefix == "xsi" and local == "type"

        return False

    def encode_data(self, data: Any) -> Optional[str]:
        if data is None:
            return None

        if isinstance(data, QName):
            uri, local = split_qname(data.text)
            prefix = prefix_exists(uri, self.ns_map)
            if prefix is None:
                prefix = generate_prefix(uri, self.ns_map)
                self.ns_map[prefix] = uri
                self.ns_context[-1][prefix] = uri

            return f"{prefix}:{local}" if prefix else local

        if isinstance(data, DataType):
            return converter.serialize(data.value, data.dtype)

        return converter.serialize(data)
