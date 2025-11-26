from typing import List

from xsdata.codegen.container import ClassContainer
from xsdata.codegen.models import Class
from xsdata.codegen.validator import ClassValidator
from xsdata.exceptions import AnalyzerValueError


class ClassAnalyzer:
    """Validate, analyze, sanitize and select the final class list to be
    generated."""

    @classmethod
    def process(cls, container: ClassContainer) -> List[Class]:
        """Run all the processes."""
        classes = container.items()
        cls.validate_references(classes)
        
        result = []
        for target in classes:
            references = cls.class_references(target)
            if references:
                result.extend(references)
            result.append(target)
            
        return result

    @classmethod
    def class_references(cls, target: Class) -> List:
        """Produce a list of instance references for the given class."""
        references = []
        for attr in target.attrs:
            if attr.reference and attr.reference not in references:
                references.append(attr.reference)
        return references

    @classmethod
    def validate_references(cls, classes: List[Class]):
        """Validate all code gen objects are not cross referenced."""
        validator = ClassValidator()
        for target in classes:
            if not validator.validate(target):
                raise AnalyzerValueError(f"Invalid class references in {target.name}")
