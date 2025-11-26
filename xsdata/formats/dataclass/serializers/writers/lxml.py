from typing import Dict
from typing import Generator
from typing import TextIO

from lxml.etree import indent
from lxml.etree import tostring
from lxml.sax import ElementTreeContentHandler

from xsdata.formats.dataclass.serializers.config import SerializerConfig
from xsdata.formats.dataclass.serializers.mixins import XmlWriter


class LxmlEventWriter(XmlWriter):
    """
    :class:`~xsdata.formats.dataclass.serializers.mixins.XmlWriter`
    implementation based on lxml package.

    Based on the :class:`lxml.sax.ElementTreeContentHandler`, converts
    sax events to an lxml ElementTree, serialize and write the result
    to the output stream. Despite that since it's lxml it's still
    pretty fast and has better support for special characters and
    encodings than native python.

    :param config: Configuration instance
    :param output: Output text stream
    :param ns_map: User defined namespace prefix-URI map
    """

    __slots__ = ()

    def __init__(self, config: SerializerConfig, output: TextIO, ns_map: Dict):
        super().__init__(config, output, ns_map)

        self.handler = ElementTreeContentHandler()

    def write(self, events: Generator):
        """TODO: Implement this function"""
        for event, *args in events:
            if event == "start":
                self.handler.startElement(*args)
            elif event == "end":
                self.handler.endElement(*args)
            elif event == "data":
                self.handler.characters(args[0])

        root = self.handler.etree.getroot()
        indent(root, space=self.config.indent)
        xml = tostring(
            root,
            encoding=self.config.encoding,
            xml_declaration=self.config.xml_declaration,
            pretty_print=True,
        )
        self.output.write(xml.decode(self.config.encoding))
