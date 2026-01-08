# Copyright (c) 2014-2015 Bruno Daniel <bruno.daniel@blue-yonder.com>
# Copyright (c) 2015-2016, 2018, 2020 Claudiu Popa <pcmanticore@gmail.com>
# Copyright (c) 2016 Ashley Whetter <ashley@awhetter.co.uk>

# Licensed under the GPL: https://www.gnu.org/licenses/old-licenses/gpl-2.0.html
# For details: https://github.com/PyCQA/pylint/blob/master/COPYING

"""This module contains the pylint checker for documentation strings."""

import astroid

from pylint.checkers import BaseChecker
from pylint.checkers import utils
from pylint.checkers.utils import node_frame_class


class DocstringChecker(BaseChecker):
    """Base class for all docstring checkers."""

    __implements__ = ()

    # configuration section name
    name = 'docstring'
    # messages
    msgs = {
        'W9001': ('Missing docstring',
                  'missing-docstring',
                  'Please add a docstring to this class.'),
        'W9002': ('Missing docstring',
                  'missing-docstring',
                  'Please add a docstring to this module.'),
        'W9003': ('Missing docstring',
                  'missing-docstring',
                  'Please add a docstring to this function.'),
        'W9004': ('Missing docstring',
                  'missing-docstring',
                  'Please add a docstring to this method.'),
        'W9005': ('Missing parameter documentation',
                  'missing-param-doc',
                  'Please add documentation for parameter %r.'),
        'W9006': ('Missing return documentation',
                  'missing-return-doc',
                  'Please add documentation about what this method returns.'),
        'W9007': ('Missing return type documentation',
                  'missing-returns-doc',
                  'Please add documentation about what this method returns.'),
    }

    options = (('accept-no-param-doc',
                {'default': True, 'type': 'yn', 'metavar': '<y or n>',
                 'help': 'Accept that parameters documentation is not present'
                         ' for public methods.'
                }),
               ('accept-no-raise-doc',
                {'default': True, 'type': 'yn', 'metavar': '<y or n>',
                 'help': 'Accept that documentation for raise exceptions is'
                         ' not present for public methods.'
                }),
               ('accept-no-return-doc',
                {'default': True, 'type': 'yn', 'metavar': '<y or n>',
                 'help': 'Accept that return documentation is not present'
                         ' for public methods.'
                }),
              )

    priority = -2

    constructor_names = {"__init__", "__new__"}
    not_needed_param_in_docstring = {'self', 'cls'}

    def visit_functiondef(self, node):
        """Called for function and method definitions.

        :param node: Node for a function or method definition in the AST
        :type node: :class:`astroid.scoped_nodes.Function`
        """
        node_allow_no_param = None
        node_doc = utils.docstringify(node.doc)
        if node.name in self.constructor_names:
            class_node = node_frame_class(node)
            if class_node is not None:
                # If the class has a docstring, do not require one
                # on the constructor.
                if class_node.doc:
                    return
        if self.config.accept_no_param_doc:
            node_allow_no_param = True
        self.check_arguments_in_docstring(
            node_doc, node.args, node, node_allow_no_param)

    def visit_raise(self, node):
        func_node = node.frame()
        if not isinstance(func_node, astroid.FunctionDef):
            return
        if not func_node.doc:
            return
        if self.config.accept_no_raise_doc:
            return
        doc = utils.docstringify(func_node.doc)
        missing_excs = doc.exceptions_not_in_docstring(node)
        self._add_raise_message(missing_excs, func_node)

    def visit_return(self, node):
        if node.value is None:
            return

        func_node = node.frame()
        if not isinstance(func_node, astroid.FunctionDef):
            return
        if not func_node.doc:
            return
        if self.config.accept_no_return_doc:
            return
        doc = utils.docstringify(func_node.doc)
        if not doc.has_returns():
            self.add_message('missing-return-doc', node=func_node)
        if not doc.has_rtype():
            self.add_message('missing-returns-doc', node=func_node)

    def check_arguments_in_docstring(self, doc, args, node, allow_no_param):
        """Check if all arguments are documented.

        :param doc: Docstring for the function or method
        :type doc: :class:`pylint.checkers.utils.Docstring`
        :param args: Arguments for the function or method
        :type args: :class:`astroid.node_classes.Arguments`
        :param node: Function or method node
        :type node: :class:`astroid.scoped_nodes.Function`
        :param allow_no_param: True if we should not warn if there is no
                               parameter documentation.
        :type allow_no_param: bool
        """
        if not doc.has_params():
            if allow_no_param:
                return
        documented_args = doc.get_params()
        missing_args = self.get_missing_args(documented_args, args)
        for arg in missing_args:
            self.add_message('missing-param-doc', args=(arg,), node=node)

    def get_missing_args(self, documented_args, arguments_node):
        """Get set of arguments that are not documented.

        :param documented_args: Set of argument names that are documented.
        :type documented_args: set
        :param arguments_node: Arguments for the function or method
        :type arguments_node: :class:`astroid.node_classes.Arguments`
        :rtype: set
        """
        expected = self._get_expected_args(arguments_node)
        return expected - documented_args - self.not_needed_param_in_docstring

    def _get_expected_args(self, arguments_node):
        """Get a set of expected argument names from the arguments node.

        :param arguments_node: Arguments for the function or method
        :type arguments_node: :class:`astroid.node_classes.Arguments`
        :rtype: set
        """
        expected = set()
        for arg in arguments_node.args:
            expected.add(arg.name)
        # Handle Python 3 keyword-only arguments
        for arg in arguments_node.kwonlyargs:
            expected.add(arg.name)
        if arguments_node.vararg is not None:
            expected.add(arguments_node.vararg)
        if arguments_node.kwarg is not None:
            expected.add(arguments_node.kwarg)
        return expected

    def _add_raise_message(self, missing_excs, func_node):
        """Add a message for each exception that is not documented.

        :param missing_excs: Set of exception names that are not documented
        :type missing_excs: set
        :param func_node: Function or method node
        :type func_node: :class:`astroid.scoped_nodes.Function`
        """
        for exc in missing_excs:
            self.add_message(
                'missing-raise-doc', args=(exc,), node=func_node)


def register(linter):
    """Required method to auto register this checker."""
    linter.register_checker(DocstringChecker(linter))