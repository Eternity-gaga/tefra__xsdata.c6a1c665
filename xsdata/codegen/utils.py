import sys
from typing import Iterator
from typing import List
from typing import Optional
from typing import Set

from xsdata.codegen.models import Attr
from xsdata.codegen.models import AttrType
from xsdata.codegen.models import Class
from xsdata.codegen.models import Extension
from xsdata.codegen.models import get_qname
from xsdata.codegen.models import get_slug
from xsdata.codegen.models import Restrictions
from xsdata.codegen.models import Status
from xsdata.exceptions import CodeGenerationError
from xsdata.models.enums import DataType
from xsdata.utils import collections
from xsdata.utils import namespaces
from xsdata.utils import text


class ClassUtils:
    """General reusable utils methods that didn't fit anywhere else."""

    @classmethod
    def find_value_attr(cls, target: Class) -> Attr:
        """
        Find the text attribute of the class.

        :raise CodeGenerationError: If no text node/attribute exists
        """
        for attr in target.attrs:
            if attr.is_text:
                return attr
        raise CodeGenerationError(f"No text attribute found in class {target.name}")

    @classmethod
    def remove_attribute(cls, target: Class, attr: Attr):
        """Safely remove the given attr from the target class by check obj ids."""
        target.attrs = [a for a in target.attrs if id(a) != id(attr)]

    @classmethod
    def clean_inner_classes(cls, target: Class):
        """Check if there are orphan inner classes and remove them."""
        target.inner = [inner for inner in target.inner 
                       if not cls.is_orphan_inner(target, inner)]

    @classmethod
    def is_orphan_inner(cls, target: Class, inner: Class) -> bool:
        """Check if there is at least once valid attr reference to the given inner class."""
        for attr in target.attrs:
            for attr_type in attr.types:
                if attr_type.qname == inner.qname:
                    return False
        return True

    @classmethod
    def clone_attribute(cls, attr: Attr, restrictions: Restrictions) -> Attr:
        """Clone the given attribute and merge its restrictions with the given instance."""
        new_attr = Attr(
            name=attr.name,
            types=attr.types.copy(),
            tag=attr.tag,
            namespace=attr.namespace,
            help=attr.help,
            restrictions=attr.restrictions.merge(restrictions),
            status=attr.status,
            default=attr.default,
            fixed=attr.fixed,
            choices=attr.choices.copy() if attr.choices else None,
            is_factory=attr.is_factory,
            is_mixed=attr.is_mixed,
            is_override=attr.is_override,
            is_prohibited=attr.is_prohibited,
            is_text=attr.is_text,
        )
        return new_attr

    @classmethod
    def find_inner(cls, source: Class, qname: str) -> Class:
        """Find an inner class by its qualified name."""
        for inner in source.inner:
            if inner.qname == qname:
                return inner
        raise CodeGenerationError(f"Inner class {qname} not found in {source.name}")

    @classmethod
    def find_attr(cls, source: Class, name: str) -> Optional[Attr]:
        """Find an attribute by name."""
        for attr in source.attrs:
            if attr.name == name:
                return attr
        return None

    @classmethod
    def unique_name(cls, name: str, reserved: Set[str]) -> str:
        """Generate a unique name by appending numbers if needed."""
        if name not in reserved:
            return name
            
        base = name
        counter = 1
        while f"{base}_{counter}" in reserved:
            counter += 1
        return f"{base}_{counter}"

    @classmethod
    def filter_types(cls, types: List[AttrType]) -> List[AttrType]:
        """
        Remove duplicate and invalid types.

        Invalid:
            1. xs:error
            2. xs:anyType and xs:anySimpleType when there are other types present
        """
        seen = set()
        filtered = []
        has_other_types = False
        
        # First pass to check for other types
        for t in types:
            if t.qname not in (DataType.ANY_TYPE, DataType.ANY_SIMPLE_TYPE, DataType.ERROR):
                has_other_types = True
                break
                
        for t in types:
            if t.qname == DataType.ERROR:
                continue
            if has_other_types and t.qname in (DataType.ANY_TYPE, DataType.ANY_SIMPLE_TYPE):
                continue
            if t.qname not in seen:
                seen.add(t.qname)
                filtered.append(t)
                
        return filtered
