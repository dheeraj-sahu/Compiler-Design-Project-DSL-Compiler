from ast_nodes import *
from typing import List, Dict, Optional, Tuple

class Diagnostic:
    def __init__(self, kind: str, msg: str, line: int = 0):
        self.kind = kind   # 'error' | 'warning' | 'info'
        self.msg = msg
        self.line = line

    def __str__(self):
        prefix = {'error': '❌ ERROR', 'warning': '⚠️  WARN ', 'info': 'ℹ️  INFO '}[self.kind]
        loc = f" (line {self.line})" if self.line else ""
        return f"{prefix}{loc}: {self.msg}"

    def to_dict(self):
        return {'kind': self.kind, 'msg': self.msg, 'line': self.line}


class ConstraintTable:
    """Parsed constraint info with magnitude buckets."""
    SMALL = 'small'    # <= 1e3
    MEDIUM = 'medium'  # <= 1e5
    LARGE = 'large'    # <= 1e6
    HUGE = 'huge'      # > 1e6

    def __init__(self):
        self.bounds: Dict[str, int] = {}
        self.magnitude: Dict[str, str] = {}

    def add(self, var: str, value: int):
        self.bounds[var] = max(self.bounds.get(var, 0), value)
        v = self.bounds[var]
        if v <= 1000:         mag = self.SMALL
        elif v <= 100_000:    mag = self.MEDIUM
        elif v <= 1_000_000:  mag = self.LARGE
        else:                 mag = self.HUGE
        self.magnitude[var] = mag

    def get_bound(self, var: str) -> int:
        return self.bounds.get(var, 0)

    def get_mag(self, var: str) -> str:
        return self.magnitude.get(var, self.SMALL)

    def __str__(self):
        rows = ["Variable | Bound     | Magnitude"]
        rows.append("-" * 35)
        for v, b in self.bounds.items():
            rows.append(f"{v:<8} | {b:<9,} | {self.magnitude[v]}")
        return '\n'.join(rows)


class SemanticAnalyzer:
    def __init__(self, program: ProgramNode):
        self.program = program
        self.diagnostics: List[Diagnostic] = []
        self.constraint_table = ConstraintTable()
        self.declared_vars: Dict[str, str] = {}  # name -> kind (array, tree, graph, grid, scalar)
        self.operations: List[str] = []

    def error(self, msg, line=0):
        self.diagnostics.append(Diagnostic('error', msg, line))

    def warn(self, msg, line=0):
        self.diagnostics.append(Diagnostic('warning', msg, line))

    def info(self, msg, line=0):
        self.diagnostics.append(Diagnostic('info', msg, line))

    def analyze(self) -> Tuple[ConstraintTable, bool]:
        p = self.program

        # ── 1. Constraints ───────────────────────
        if p.constraints:
            for c in p.constraints.constraints:
                if c.op in ('<=', '<', '='):
                    self.constraint_table.add(c.var, c.value)

        # ── 2. Input declarations ─────────────────
        if p.input_block:
            for decl in p.input_block.decls:
                if isinstance(decl, ArrayDecl):
                    self.declared_vars[decl.name] = 'array'
                    if decl.size_var not in self.constraint_table.bounds:
                        self.warn(
                            f"Array '{decl.name}' uses size '{decl.size_var}' but no constraint found for it.",
                            decl.line
                        )
                elif isinstance(decl, TreeDecl):
                    self.declared_vars[decl.name] = 'tree'
                    if decl.size_var not in self.constraint_table.bounds:
                        self.warn(
                            f"Tree '{decl.name}' uses size '{decl.size_var}' but no constraint found for it.",
                            decl.line
                        )
                elif isinstance(decl, GraphDecl):
                    self.declared_vars[decl.name] = 'graph'
                elif isinstance(decl, GridDecl):
                    self.declared_vars[decl.name] = 'grid'
                elif isinstance(decl, ScalarDecl):
                    self.declared_vars[decl.name] = 'scalar'

        # ── 3. Operations cross-checks ────────────
        if p.operations:
            self.operations = [op.name for op in p.operations.ops]

            has_tree = 'tree' in self.declared_vars.values()
            has_array = 'array' in self.declared_vars.values()
            has_graph = 'graph' in self.declared_vars.values()
            has_grid = 'grid' in self.declared_vars.values()

            tree_ops = {'lca', 'path_sum', 'path_min', 'path_max'}
            graph_ops = {'shortest_path', 'mst', 'scc', 'topo_sort'}
            array_ops = {'range_query', 'range_update', 'point_update'}
            grid_ops = {'bfs', 'dfs'}

            for op in self.operations:
                if op in tree_ops and not has_tree:
                    self.error(
                        f"Operation '{op}' requires a tree in the input block, but none was declared.",
                        p.operations.line
                    )
                if op in graph_ops and not has_graph and not has_tree:
                    self.error(
                        f"Operation '{op}' requires a graph (or tree) in the input block.",
                        p.operations.line
                    )
                if op in array_ops and not has_array:
                    self.warn(
                        f"Operation '{op}' is typically used on arrays, but none was declared.",
                        p.operations.line
                    )

            # Conflict checks
            if 'mst' in self.operations:
                tree_decl = next((d for d in p.input_block.decls
                                  if isinstance(d, GraphDecl) and d.directed), None) if p.input_block else None
                if tree_decl:
                    self.error("MST is not defined for directed graphs.", p.operations.line)

            if 'topo_sort' in self.operations:
                directed = any(isinstance(d, GraphDecl) and d.directed
                               for d in p.input_block.decls) if p.input_block else False
                if not directed:
                    self.warn(
                        "topo_sort is only meaningful on directed graphs. "
                        "Consider marking your graph as 'directed'.",
                        p.operations.line
                    )

        # ── 4. Performance hints ──────────────────
        q_bound = self.constraint_table.get_bound('q')
        n_bound = self.constraint_table.get_bound('n')

        if q_bound > 500_000:
            self.info(f"q={q_bound:,} is large — fast I/O will be emitted automatically.")

        if n_bound > 100_000 and 'lca' in self.operations:
            self.info(f"n={n_bound:,} with LCA: using binary lifting (O(n log n) preprocessing, O(log n) query).")

        if 'range_update' in self.operations and 'range_query' in self.operations:
            self.info("Both range_update + range_query detected — will emit lazy segment tree.")

        has_errors = any(d.kind == 'error' for d in self.diagnostics)
        return self.constraint_table, not has_errors