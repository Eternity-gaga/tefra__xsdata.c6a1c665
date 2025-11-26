from xsdata.codegen.mixins import HandlerInterface
from xsdata.codegen.models import Attr
from xsdata.codegen.models import Class
from xsdata.codegen.utils import ClassUtils
from xsdata.utils.collections import group_by
from xsdata.utils.constants import DEFAULT_ATTR_NAME


def attr_group_name(x: Attr) -> str:
    return x.slug or DEFAULT_ATTR_NAME


class RenameDuplicateAttributes(HandlerInterface):
    """Resolve attribute name conflicts defined in the class."""

    __slots__ = ()

    def process(self, target: Class):
        """Sanitize duplicate attribute names that might exist by applying to
        rename strategies."""
        groups = group_by(target.attrs, attr_group_name)
        for items in groups.values():
            if len(items) > 1:
                ClassUtils.rename_duplicate_attributes(items)
