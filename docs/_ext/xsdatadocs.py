import shlex
import subprocess
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple
from typing import TYPE_CHECKING

from docutils import nodes
from docutils.nodes import Element
from docutils.nodes import Node
from docutils.parsers.rst import directives  # type: ignore
from sphinx.directives.code import container_wrapper
from sphinx.locale import __
from sphinx.util import logging
from sphinx.util import parselinenos
from sphinx.util.docutils import SphinxDirective
from sphinx.util.typing import OptionSpec

if TYPE_CHECKING:
    from sphinx.application import Sphinx

logger = logging.getLogger(__name__)


class CLI(SphinxDirective):
    has_content = False
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = True
    option_spec: OptionSpec = {'force': directives.flag, 'language':
        directives.unchanged_required, 'lines': directives.
        unchanged_required, 'caption': directives.unchanged, 'class':
        directives.class_option, 'name': directives.unchanged}

    def run(self) -> List[Node]:
        """Process the CLI directive and return the nodes to add to the document."""
        command = self.arguments[0]
        try:
            output = self.execute()
        except subprocess.CalledProcessError as exc:
            logger.warning(__('Command %r failed: %s'), command, exc)
            return []

        if 'lines' in self.options:
            output = self.lines_filter(output)

        literal = nodes.literal_block(output, output)
        literal['language'] = self.options.get('language', 'none')
        if 'class' in self.options:
            literal['classes'].extend(self.options['class'])

        if 'caption' in self.options:
            node = container_wrapper(self, literal, self.options['caption'])
            node['classes'].extend(self.options.get('class', []))
            return [node]
        else:
            return [literal]

    def execute(self) -> str:
        """Execute the command and return its output."""
        command = self.arguments[0]
        if 'force' not in self.options and not self.config.cli_run_commands:
            return f"Command: {command} (not executed)"

        try:
            args = shlex.split(command)
            result = subprocess.run(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=True
            )
            return result.stdout
        except subprocess.CalledProcessError as exc:
            logger.warning(__('Command %r failed: %s'), command, exc)
            raise
        except Exception as exc:
            logger.warning(__('Error executing command %r: %s'), command, exc)
            raise

    def lines_filter(self, text: str, location: Tuple[str, int] = None) -> str:
        """Filter the text to include only specified lines."""
        lines = text.splitlines(True)
        try:
            linelist = parselinenos(self.options['lines'], len(lines))
        except ValueError as err:
            if location:
                logger.warning('line number spec is invalid: %s', err, location=location)
            else:
                logger.warning('line number spec is invalid: %s', err)
            return text

        return ''.join(lines[i] for i in linelist if i < len(lines))


def setup(app: "Sphinx") -> Dict[str, Any]:
    directives.register_directive("cli", CLI)

    return {
        "version": "builtin",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
