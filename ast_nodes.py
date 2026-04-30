from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

# ──────────────────────────────────────────────
# Base
# ──────────────────────────────────────────────
@dataclass
class Node:
    line: int = 0

    def accept(self, visitor):
        method = 'visit_' + type(self).__name__
        return getattr(visitor, method, visitor.generic_visit)(self)

# ──────────────────────────────────────────────
# Constraints
# ──────────────────────────────────────────────
@dataclass
class Constraint(Node):
    var: str = ""
    op: str = ""          # '<=', '>=', '='
    value: int = 0

@dataclass
class ConstraintsBlock(Node):
    constraints: List[Constraint] = field(default_factory=list)

# ──────────────────────────────────────────────
# Input declarations
# ──────────────────────────────────────────────
@dataclass
class ArrayDecl(Node):
    name: str = ""
    size_var: str = ""
    elem_type: str = ""   # int, long, float, bool, char

@dataclass
class TreeDecl(Node):
    name: str = ""
    size_var: str = ""
    weighted: bool = False
    directed: bool = False
    rooted: bool = True

@dataclass
class GraphDecl(Node):
    name: str = ""
    nodes_var: str = ""
    edges_var: str = ""
    weighted: bool = False
    directed: bool = False

@dataclass
class GridDecl(Node):
    name: str = ""
    rows_var: str = ""
    cols_var: str = ""
    elem_type: str = 'char'

@dataclass
class ScalarDecl(Node):
    name: str = ""
    var_type: str = ""

@dataclass
class InputBlock(Node):
    decls: List[Node] = field(default_factory=list)

# ──────────────────────────────────────────────
# Operations
# ──────────────────────────────────────────────
@dataclass
class Operation(Node):
    name: str = ""       # 'lca', 'path_sum', etc.

@dataclass
class OperationsBlock(Node):
    ops: List[Operation] = field(default_factory=list)

# ──────────────────────────────────────────────
# Output
# ──────────────────────────────────────────────
@dataclass
class OutputBlock(Node):
    mode: str = ""       # 'per_query', 'single'
    out_type: str = ""   # 'int', 'long', etc.

# ──────────────────────────────────────────────
# Root
# ──────────────────────────────────────────────
@dataclass
class ProgramNode(Node):
    name: str = ""
    constraints: Optional[ConstraintsBlock] = None
    input_block: Optional[InputBlock] = None
    operations: Optional[OperationsBlock] = None
    output: Optional[OutputBlock] = None


# ──────────────────────────────────────────────
# Pretty printer
# ──────────────────────────────────────────────
class ASTPrinter:
    def __init__(self):
        self.indent = 0
        self.lines = []

    def _line(self, s):
        self.lines.append('  ' * self.indent + s)

    def print(self, node: Node) -> str:
        self._visit(node)
        return '\n'.join(self.lines)

    def _visit(self, node):
        if isinstance(node, ProgramNode):
            self._line(f'Program: "{node.name}"')
            self.indent += 1
            if node.constraints: self._visit(node.constraints)
            if node.input_block:  self._visit(node.input_block)
            if node.operations:   self._visit(node.operations)
            if node.output:       self._visit(node.output)
            self.indent -= 1

        elif isinstance(node, ConstraintsBlock):
            self._line('ConstraintsBlock')
            self.indent += 1
            for c in node.constraints:
                self._line(f'{c.var} {c.op} {c.value}')
            self.indent -= 1

        elif isinstance(node, InputBlock):
            self._line('InputBlock')
            self.indent += 1
            for d in node.decls:
                self._visit(d)
            self.indent -= 1

        elif isinstance(node, ArrayDecl):
            self._line(f'ArrayDecl: {node.name}[{node.size_var}] of {node.elem_type}')

        elif isinstance(node, TreeDecl):
            mods = []
            if node.weighted: mods.append('weighted')
            if node.directed: mods.append('directed')
            if node.rooted:   mods.append('rooted')
            mod_str = f' ({", ".join(mods)})' if mods else ''
            self._line(f'TreeDecl: {node.name} of {node.size_var} nodes{mod_str}')

        elif isinstance(node, GraphDecl):
            mods = []
            if node.weighted: mods.append('weighted')
            if node.directed: mods.append('directed')
            self._line(f'GraphDecl: {node.name} {node.nodes_var} nodes, {node.edges_var} edges ({", ".join(mods)})')

        elif isinstance(node, GridDecl):
            self._line(f'GridDecl: {node.name}[{node.rows_var}][{node.cols_var}] of {node.elem_type}')

        elif isinstance(node, ScalarDecl):
            self._line(f'ScalarDecl: {node.name}: {node.var_type}')

        elif isinstance(node, OperationsBlock):
            self._line('OperationsBlock')
            self.indent += 1
            for op in node.ops:
                self._line(op.name)
            self.indent -= 1

        elif isinstance(node, OutputBlock):
            self._line(f'OutputBlock: {node.mode} {node.out_type}')

        else:
            self._line(repr(node))