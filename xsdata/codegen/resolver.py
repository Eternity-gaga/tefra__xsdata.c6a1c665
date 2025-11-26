import logging
import re
from typing import Dict
from typing import List

from toposort import toposort_flatten

from xsdata.codegen.models import Class
from xsdata.codegen.models import get_slug
from xsdata.codegen.models import Import
from xsdata.exceptions import ResolverValueError
from xsdata.utils import collections

logger = logging.getLogger(__name__)


class DependenciesResolver:
    __slots__ = ('packages', 'aliases', 'imports', 'class_list',
        'class_map', 'package')

    def __init__(self, packages: Dict[str, str]):
        """Initialize the dependencies resolver with package mappings."""
        self.packages = packages
        self.aliases = {}
        self.imports = []
        self.class_list = []
        self.class_map = {}
        self.package = None

    def process(self, classes: List[Class]):
        """
        Resolve the dependencies for the given list of classes and the target
        package.

        Reset aliases and imports from any previous runs keep the record
        of the processed class names
        """
        self.aliases.clear()
        self.imports.clear()
        self.class_list = self.create_class_list(classes)
        self.class_map = self.create_class_map(classes)

    def sorted_imports(self) -> List[Import]:
        """Return a new sorted by name list of import packages."""
        return sorted(self.imports, key=lambda x: x.name)

    def sorted_classes(self) -> List[Class]:
        """Return an iterator of classes property sorted for generation and
        apply import aliases."""
        for name in self.class_list:
            cls = self.class_map.get(name)
            if cls:
                self.apply_aliases(cls)
                yield cls

    def apply_aliases(self, target: Class):
        """Iterate over the target class dependencies and set the type
        aliases."""
        for dependency in target.dependencies():
            if dependency in self.aliases:
                target.replace(dependency, self.aliases[dependency])

    def resolve_imports(self):
        """Walk the import qualified names, check for naming collisions and add
        the necessary code generator import instance."""
        imports = {}
        protected = {get_slug(name) for name in self.class_map}

        for qname in self.import_classes():
            try:
                package = self.find_package(qname)
                imports.setdefault(package, set()).add(qname)
            except ResolverValueError:
                logger.warning("Missing package for %s", qname)

        for package, names in imports.items():
            for name in names:
                self.imports.append(Import(name=name, package=package))

        self.resolve_conflicts(self.imports, protected)

    def set_aliases(self):
        """Set aliases for imported classes that have naming conflicts."""
        slugs = collections.unique_sequence(get_slug(x.name) for x in self.imports)
        conflicts = collections.find_duplicates(slugs)

        for name in conflicts:
            if name not in self.aliases:
                self.aliases[name] = f"{name}_"

    @classmethod
    def resolve_conflicts(cls, imports: List[Import], protected: set):
        """Resolve naming conflicts between imports and protected names."""
        for imp in imports:
            slug = get_slug(imp.name)
            if slug in protected:
                imp.alias = f"{slug}_"

    def find_package(self, qname: str) -> str:
        """
        Return the package name for the given qualified class name.

        :raises ResolverValueError: if name doesn't exist.
        """
        if qname not in self.packages:
            raise ResolverValueError(f"Unknown qualified name: {qname}")
        return self.packages[qname]

    def import_classes(self) -> List[str]:
        """Return a list of class that need to be imported."""
        return [
            qname for qname in self.class_list
            if qname in self.packages and qname not in self.class_map
        ]

    @staticmethod
    def create_class_list(classes: List[Class]) -> List[str]:
        """Use topology sort to return a flat list for all the dependencies."""
        graph = {}
        for cls in classes:
            deps = set()
            for dep in cls.dependencies():
                deps.add(dep)
            graph[cls.name] = deps

        return toposort_flatten(graph)

    @staticmethod
    def create_class_map(classes: List[Class]) -> Dict[str, Class]:
        """Index the list of classes by name."""
        return {cls.name: cls for cls in classes}
