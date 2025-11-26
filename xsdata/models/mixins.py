from dataclasses import dataclass
from dataclasses import field
from dataclasses import fields
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterator
from typing import List
from typing import Optional

from xsdata.exceptions import SchemaValueError
from xsdata.formats.dataclass.models.elements import XmlType
from xsdata.models.enums import DataType
from xsdata.models.enums import FormType
from xsdata.models.enums import Namespace
from xsdata.models.enums import NamespaceType
from xsdata.utils import text
from xsdata.utils.constants import return_true


@dataclass
class ElementBase:
    """
    Base xsd schema model.

    :param index: Occurrence position inside the definition
    :param ns_map: Namespace prefix-URI map
    """
    index: int = field(default_factory=int, init=False, metadata={'type':
        'Ignore'})
    ns_map: Dict[str, str] = field(default_factory=dict, init=False,
        metadata={'type': 'Ignore'})

    @property
    def class_name(self) -> str:
        """Return the schema element class name."""
        return self.__class__.__name__

    @property
    def default_type(self) -> str:
        """Return the default type if the given element has not specific type."""
        return "xs:string"

    @property
    def default_value(self) -> Any:
        """Return the default or the fixed attribute value."""
        return getattr(self, "default", getattr(self, "fixed", None))

    @property
    def display_help(self) -> Optional[str]:
        """Return the display help for this element."""
        return getattr(self, "annotation", None)

    @property
    def bases(self) -> Iterator[str]:
        """Return an iterator of all the base types."""
        return iter(getattr(self, "base", []))

    @property
    def has_children(self) -> bool:
        """Return whether or not this element has any children."""
        return len(list(self.children())) > 0

    @property
    def has_form(self) -> bool:
        """Return whether or not this element has the form attribute."""
        return hasattr(self, "form")

    @property
    def is_abstract(self) -> bool:
        """Return whether or not this element is defined as abstract."""
        return getattr(self, "abstract", False)

    @property
    def is_property(self) -> bool:
        """Return whether this element is qualified to be a class property."""
        return not (self.is_abstract or self.is_wildcard)

    @property
    def is_fixed(self) -> bool:
        """Return whether or not this element has a fixed value."""
        return hasattr(self, "fixed")

    @property
    def is_mixed(self) -> bool:
        """Return whether or not this element accepts mixed content value."""
        return getattr(self, "mixed", False)

    @property
    def is_nillable(self) -> bool:
        """Return whether or not this element is accepts empty empty values."""
        return getattr(self, "nillable", False)

    @property
    def is_qualified(self) -> bool:
        """Return whether or not this element name needs to be referenced with
        the target namespace."""
        form = getattr(self, "form", None)
        if form is not None:
            return form == FormType.QUALIFIED
        return True

    @property
    def is_ref(self) -> bool:
        """Return whether or not this element is a reference to another
        element."""
        return hasattr(self, "ref")

    @property
    def is_wildcard(self) -> bool:
        """Return whether or not this element is a wildcard
        element/attribute."""
        return getattr(self, "wildcard", False)

    @property
    def prefix(self) -> Optional[str]:
        """Return the namespace prefix for this element's type."""
        if hasattr(self, "type"):
            return self.type.split(":")[0] if ":" in self.type else None
        return None

    @property
    def raw_namespace(self) -> Optional[str]:
        """Return if present the target namespace attribute value."""
        return getattr(self, "target_namespace", None)

    @property
    def real_name(self) -> str:
        """
        Return the real name for this element by looking by looking either to
        the name or ref attribute value.

        :raises SchemaValueError: when instance has no name/ref
            attribute.
        """
        if hasattr(self, "name"):
            return self.name
        if hasattr(self, "ref"):
            return self.ref.split(":")[-1] if ":" in self.ref else self.ref
        raise SchemaValueError("Element has neither name nor ref attribute")

    @property
    def attr_types(self) -> Iterator[str]:
        """Return the attribute types for this element."""
        if hasattr(self, "attributes"):
            for attr in self.attributes:
                if hasattr(attr, "type"):
                    yield attr.type
        return iter([])

    @property
    def substitutions(self) -> List[str]:
        """Return the substitution groups of this element."""
        return getattr(self, "substitution_groups", [])

    @property
    def xs_prefix(self) -> Optional[str]:
        """Return the xml schema uri prefix."""
        for prefix, uri in self.ns_map.items():
            if uri == Namespace.XS.uri:
                return prefix
        return None

    def get_restrictions(self) -> Dict[str, Any]:
        """Return the restrictions dictionary of this element."""
        restrictions = {}
        for field_info in fields(self):
            if field_info.name in ("min_occurs", "max_occurs", "length", 
                                 "min_length", "max_length", "total_digits",
                                 "fraction_digits", "pattern", "white_space",
                                 "explicit_timezone", "min_inclusive",
                                 "max_inclusive", "min_exclusive",
                                 "max_exclusive"):
                value = getattr(self, field_info.name, None)
                if value is not None:
                    restrictions[field_info.name] = value
        return restrictions

    def children(self, condition: Callable = return_true) -> Iterator['ElementBase']:
        """Iterate over all the ElementBase children of this element that match
        the given condition if any."""
        if hasattr(self, "elements"):
            for child in self.elements:
                if isinstance(child, ElementBase) and condition(child):
                    yield child
        return iter([])


def text_node(**kwargs: Any) -> Any:
    """Shortcut method for text node fields."""
    metadata = extract_metadata(kwargs, type=XmlType.TEXT)
    add_default_value(kwargs, optional=False)

    return field(metadata=metadata, **kwargs)


def attribute(optional: bool = True, **kwargs: Any) -> Any:
    """Shortcut method for attribute fields."""
    metadata = extract_metadata(kwargs, type=XmlType.ATTRIBUTE)
    add_default_value(kwargs, optional=optional)

    return field(metadata=metadata, **kwargs)


def element(optional: bool = True, **kwargs: Any) -> Any:
    """Shortcut method for element fields."""
    metadata = extract_metadata(kwargs, type=XmlType.ELEMENT)
    add_default_value(kwargs, optional=optional)

    return field(metadata=metadata, **kwargs)


def add_default_value(params: Dict, optional: bool):
    """Add default value to the params if it's missing and its marked as
    optional."""

    if optional and not ("default" in params or "default_factory" in params):
        params["default"] = None


def array_element(**kwargs: Any) -> Any:
    """Shortcut method for list element fields."""
    metadata = extract_metadata(kwargs, type=XmlType.ELEMENT)
    return field(metadata=metadata, default_factory=list, **kwargs)


def array_any_element(**kwargs: Any) -> Any:
    """Shortcut method for list wildcard fields."""
    metadata = extract_metadata(
        kwargs, type=XmlType.WILDCARD, namespace=NamespaceType.ANY_NS
    )
    return field(metadata=metadata, default_factory=list, **kwargs)


def extract_metadata(params: Dict, **kwargs: Any) -> Dict:
    """Extract not standard dataclass field parameters to a new metadata
    dictionary and merge with any provided keyword arguments."""
    metadata = {
        key: params.pop(key) for key in list(params.keys()) if key not in FIELD_PARAMS
    }
    metadata.update(kwargs)
    return metadata


FIELD_PARAMS = (
    "default",
    "default_factory",
    "init",
    "repr",
    "hash",
    "compare",
)
