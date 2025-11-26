from typing import Dict
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

from xsdata.codegen.models import Attr
from xsdata.codegen.models import AttrType
from xsdata.codegen.models import Class
from xsdata.codegen.models import Extension
from xsdata.codegen.models import Restrictions
from xsdata.models.enums import DataType
from xsdata.models.enums import Tag
from xsdata.models.mixins import ElementBase
from xsdata.models.xsd import Attribute
from xsdata.models.xsd import AttributeGroup
from xsdata.models.xsd import ComplexType
from xsdata.models.xsd import Element
from xsdata.models.xsd import Group
from xsdata.models.xsd import Schema
from xsdata.models.xsd import SimpleType
from xsdata.utils import collections
from xsdata.utils import text
from xsdata.utils.namespaces import build_qname
from xsdata.utils.namespaces import is_default
from xsdata.utils.namespaces import prefix_exists


class SchemaMapper:
    """Map a schema instance to classes, extensions and attributes."""

    @classmethod
    def map(cls, schema: Schema) -> List[Class]:
        """Map schema children elements to classes."""
        result = []
        for element in cls.root_elements(schema):
            result.append(cls.build_class(
                element,
                container=schema.location,
                location=schema.location,
                target_namespace=schema.target_namespace
            ))
        return result

    @classmethod
    def root_elements(cls, schema: Schema):
        """Return all valid schema elements that can be converted to classes."""
        for item in schema.iter_children():
            if cls.is_class(item):
                yield item

    @classmethod
    def build_class(cls, obj: ElementBase, container: str, location: str,
                   target_namespace: Optional[str]) -> Class:
        """Build and return a class instance."""
        namespace = cls.element_namespace(obj, target_namespace)
        name = text.alnum(obj.name or "Anonymous")
        target = Class(
            name=name,
            qname=build_qname(namespace, name),
            container=container,
            location=location,
            namespace=namespace,
            substitutions=cls.build_substitutions(obj, target_namespace)
        )

        cls.build_class_attributes(obj, target)
        cls.build_class_extensions(obj, target)

        for inner in cls.build_inner_classes(obj, location, namespace):
            target.inner.append(inner)

        return target

    @classmethod
    def build_substitutions(cls, obj: ElementBase, target_namespace: Optional[str]) -> List[str]:
        if not isinstance(obj, Element) or not obj.substitution_group:
            return []

        return [build_qname(cls.element_namespace(obj, target_namespace), obj.substitution_group)]

    @classmethod
    def build_class_attributes(cls, obj: ElementBase, target: Class):
        """Build the target class attributes from the given ElementBase children."""
        restrictions = Restrictions()
        for child, child_restrictions in cls.element_children(obj, restrictions):
            cls.build_class_attribute(target, child, child_restrictions)

    @classmethod
    def build_class_extensions(cls, obj: ElementBase, target: Class):
        """Build the item class extensions from the given ElementBase children."""
        for extension in cls.children_extensions(obj, target):
            target.extensions.append(extension)

    @classmethod
    def build_data_type(cls, target: Class, name: str, forward: bool = False) -> AttrType:
        """Create an attribute type for the target class."""
        return AttrType(
            qname=build_qname(target.namespace, name),
            forward=forward
        )

    @classmethod
    def element_children(cls, obj: ElementBase, parent_restrictions: Restrictions) -> Iterator[Tuple[ElementBase, Restrictions]]:
        """Recursively find and return all child elements that are qualified to be class attributes."""
        if isinstance(obj, (ComplexType, Group, AttributeGroup)):
            for child in obj.iter_children():
                if isinstance(child, (Element, Attribute, Group)):
                    restrictions = parent_restrictions.clone()
                    if child.restrictions:
                        restrictions.merge(child.restrictions)
                    yield child, restrictions

    @classmethod
    def element_namespace(cls, obj: ElementBase, target_namespace: Optional[str]) -> Optional[str]:
        """
        Return the target namespace for the given schema element.
        """
        if obj.namespace:
            return obj.namespace

        if prefix_exists(obj.prefix, obj.ns_map):
            return obj.ns_map[obj.prefix]

        if isinstance(obj, (Element, Attribute)) and obj.qualified:
            return target_namespace

        if isinstance(obj, Element) and not obj.qualified:
            return ""

        return None

    @classmethod
    def children_extensions(cls, obj: ElementBase, target: Class) -> Iterator[Extension]:
        """Recursively find and return all target's Extension classes."""
        if isinstance(obj, (ComplexType, SimpleType)) and obj.type:
            yield cls.build_class_extension(
                tag=obj.tag,
                target=target,
                name=obj.type,
                restrictions=obj.restrictions.asdict() if obj.restrictions else {}
            )

    @classmethod
    def build_class_extension(cls, tag: str, target: Class, name: str,
                             restrictions: Dict) -> Extension:
        """Create an extension for the target class."""
        return Extension(
            tag=tag,
            type=AttrType(qname=build_qname(target.namespace, name)),
            restrictions=Restrictions(**restrictions)
        )

    @classmethod
    def build_class_attribute(cls, target: Class, obj: ElementBase,
                            parent_restrictions: Restrictions):
        """Generate and append an attribute field to the target class."""
        attr = Attr(
            name=text.alnum(obj.name),
            types=cls.build_class_attribute_types(target, obj),
            tag=obj.tag,
            namespace=cls.element_namespace(obj, target.namespace),
            restrictions=parent_restrictions
        )
        target.attrs.append(attr)

    @classmethod
    def build_class_attribute_types(cls, target: Class, obj: ElementBase) -> List[AttrType]:
        """Convert real type and anonymous inner types to an attribute type list."""
        types = []
        if obj.type:
            types.append(cls.build_data_type(target, obj.type))

        if isinstance(obj, (Element, Attribute)) and obj.types:
            for type_obj in obj.types:
                types.append(cls.build_data_type(target, type_obj.name, forward=True))

        return types

    @classmethod
    def build_inner_classes(cls, obj: ElementBase, location: str, namespace: Optional[str]) -> Iterator[Class]:
        """Find and convert anonymous types to a class instances."""
        if isinstance(obj, (ComplexType, SimpleType)) and obj.types:
            for type_obj in obj.types:
                if not type_obj.name:
                    yield cls.build_class(
                        type_obj,
                        container=location,
                        location=location,
                        target_namespace=namespace
                    )

    @classmethod
    def is_class(cls, item: ElementBase) -> bool:
        """Check if the element can be converted to a class."""
        return isinstance(item, (Element, ComplexType, SimpleType, Group, AttributeGroup))
