from typing import Any
from typing import List

from xsdata.codegen.mixins import RelativeHandlerInterface
from xsdata.codegen.models import Class
from xsdata.models.enums import Tag


class SanitizeEnumerationClass(RelativeHandlerInterface):
    """Enumeration class processor."""
    __slots__ = ()

    def process(self, target: Class):
        """
        Process class receiver.

        Steps:
            1. Filter attrs not derived from xs:enumeration
            2. Flatten attrs derived from xs:union of enumerations
        """
        self.filter(target)
        self.flatten(target)

    @classmethod
    def filter(cls, target: Class):
        """Filter attrs not derived from xs:enumeration if there are any
        xs:enumeration attrs."""
        has_enumerations = any(attr.tag == Tag.ENUMERATION for attr in target.attrs)
        if has_enumerations:
            target.attrs = [attr for attr in target.attrs if attr.tag == Tag.ENUMERATION]

    def flatten(self, target: Class):
        """
        Flatten attrs derived from xs:union of enumeration classes.

        Find the enumeration classes and merge all of their members in
        the target class.
        """
        for attr in list(target.attrs):
            if attr.tag == Tag.UNION:
                for source in attr.sources:
                    source_class = self.find_class(source.qname)
                    if source_class and any(a.tag == Tag.ENUMERATION for a in source_class.attrs):
                        target.attrs.extend(
                            a.clone() for a in source_class.attrs 
                            if a.tag == Tag.ENUMERATION
                        )
                target.attrs.remove(attr)
