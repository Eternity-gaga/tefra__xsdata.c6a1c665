from typing import Optional

from xsdata.codegen.mixins import RelativeHandlerInterface
from xsdata.codegen.models import Attr
from xsdata.codegen.models import Class
from xsdata.utils.namespaces import build_qname


class UnnestInnerClasses(RelativeHandlerInterface):
    """Unnest class processor."""
    __slots__ = ()

    def process(self, target: Class):
        """
        Promote enumeration classes to root classes.

        Candidates
            - Enumerations
            - All if config is enabled
        """
        for inner in list(target.inner):
            if inner.is_enumeration or self.container.config.unnest_classes:
                self.promote(target, inner)

    def promote(self, target: Class, inner: Class):
        """Promote an inner class to root level and update references."""
        # Create a new unique name for the promoted class
        new_name = f"{target.name}_{inner.name}"
        clone = self.clone_class(inner, new_name)
        
        # Add the clone to the container
        self.container.add(clone)
        
        # Find and update all references to the inner class
        qname = build_qname(target.target_namespace, inner.name)
        new_qname = build_qname(clone.target_namespace, clone.name)
        
        # Update references in the parent class
        for attr in target.attrs:
            self.update_types(attr, qname, new_qname)
        
        # Update references in other classes
        for other in self.container:
            if other is not target:
                for attr in other.attrs:
                    self.update_types(attr, qname, new_qname)
        
        # Remove the inner class from the parent
        target.inner.remove(inner)

    @classmethod
    def clone_class(cls, inner: Class, name: str) -> Class:
        """Create a clone of the inner class with a new name."""
        clone = Class(
            name=name,
            namespace=inner.namespace,
            target_namespace=inner.target_namespace,
            location=inner.location,
            module=inner.module,
            mixed=inner.mixed,
            abstract=inner.abstract,
            nillable=inner.nillable,
            restrictions=inner.restrictions,
            substitutions=inner.substitutions,
            type=inner.type,
            package=inner.package,
        )
        
        clone.attrs.extend(inner.attrs)
        clone.inner.extend(inner.inner)
        return clone

    @classmethod
    def update_types(cls, attr: Attr, search: str, replace: str):
        """Update attribute types that match the search qname."""
        if attr.types and any(t.qname == search for t in attr.types):
            for t in attr.types:
                if t.qname == search:
                    t.qname = replace

    @classmethod
    def find_forward_attr(cls, target: Class, qname: str) -> Optional[Attr]:
        """Find an attribute in the target class that references the qname."""
        for attr in target.attrs:
            if attr.types and any(t.qname == qname for t in attr.types):
                return attr
        return None
