from xsdata.codegen.mixins import HandlerInterface
from xsdata.codegen.models import Attr
from xsdata.codegen.models import Class
from xsdata.codegen.models import get_restriction_sequence
from xsdata.utils import collections


class ResetAttributeSequences(HandlerInterface):
    """Validate if fields are part of a repeatable sequence otherwise reset the
    sequence flag."""

    __slots__ = ()

    def process(self, target: Class):
        groups = collections.group_by(target.attrs, get_restriction_sequence)
        for sequence, attrs in groups.items():
            if not sequence:
                continue

            if len(attrs) == 1:
                attrs[0].restrictions.sequence = None
            else:
                for attr in attrs:
                    if not self.is_repeatable_sequence(attr):
                        attr.restrictions.sequence = None

    @classmethod
    def is_repeatable_sequence(cls, attr: Attr) ->bool:
        """Check if the attribute is part of a repeatable sequence by verifying its max_occurs restriction."""
        if not attr.restrictions or not hasattr(attr.restrictions, 'max_occurs'):
            return False
    
        max_occurs = attr.restrictions.max_occurs
        return max_occurs is None or max_occurs > 1
