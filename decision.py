"""
Decision Engine: Takes the validated AST + ConstraintTable and produces
a "ProblemProfile" — the recipe for code generation.
"""
from ast_nodes import *
from semantic import ConstraintTable
from dataclasses import dataclass, field
from typing import List, Set, Optional

@dataclass
class ProblemProfile:
    # Data structures to emit
    use_bit: bool = False
    use_segtree: bool = False
    use_segtree_lazy: bool = False
    use_hld: bool = False
    use_binary_lifting: bool = False
    use_sparse_table: bool = False
    use_dsu: bool = False
    use_dijkstra: bool = False
    use_bellman_ford: bool = False
    use_bfs_grid: bool = False
    use_dfs: bool = False
    use_topo: bool = False
    use_kosaraju: bool = False

    # I/O strategy
    fast_io: bool = False
    ultra_fast_io: bool = False  # manual char buffer

    # Sizes
    n_var: str = 'n'
    q_var: str = 'q'
    n_bound: int = 0
    q_bound: int = 0

    # Output
    output_mode: str = 'per_query'   # 'per_query' | 'single'
    output_type: str = 'int'

    # Input info
    has_tree: bool = False
    has_graph: bool = False
    has_array: bool = False
    has_grid: bool = False
    tree_weighted: bool = False
    graph_directed: bool = False
    graph_weighted: bool = False
    array_type: str = 'int'
    array_name: str = 'a'
    array_size: str = 'n'
    tree_name: str = 'T'
    tree_size: str = 'n'
    graph_name: str = 'G'
    grid_name: str = 'grid'
    grid_rows: str = 'n'
    grid_cols: str = 'm'
    grid_type: str = 'char'

    # Decision reasoning log
    reasoning: List[str] = field(default_factory=list)

    def log(self, msg: str):
        self.reasoning.append(msg)


class DecisionEngine:
    def __init__(self, program: ProgramNode, ct: ConstraintTable):
        self.program = program
        self.ct = ct
        self.ops: Set[str] = set()
        self.profile = ProblemProfile()

    def decide(self) -> ProblemProfile:
        p = self.profile
        ct = self.ct

        # Gather operations
        if self.program.operations:
            self.ops = {op.name for op in self.program.operations.ops}

        # Constraint sizes
        p.n_bound = ct.get_bound('n')
        p.q_bound = ct.get_bound('q')

        # ── I/O decision ──────────────────────────────────────────────────
        if p.q_bound > 500_000:
            p.ultra_fast_io = True
            p.fast_io = True
            p.log(f"q={p.q_bound:,}: using ultra-fast manual char-buffer I/O")
        elif p.q_bound > 100_000 or p.n_bound > 100_000:
            p.fast_io = True
            p.log(f"n={p.n_bound:,}, q={p.q_bound:,}: using fast I/O (custom read)")
        else:
            p.log("Small constraints: standard cin/cout with sync_off is fine")
            p.fast_io = True  # always emit it; it never hurts

        # ── Extract input info ────────────────────────────────────────────
        if self.program.input_block:
            for decl in self.program.input_block.decls:
                if isinstance(decl, TreeDecl):
                    p.has_tree = True
                    p.tree_name = decl.name
                    p.tree_size = decl.size_var
                    p.tree_weighted = decl.weighted
                    p.log(f"Tree '{decl.name}' detected (weighted={decl.weighted})")
                elif isinstance(decl, GraphDecl):
                    p.has_graph = True
                    p.graph_name = decl.name
                    p.graph_directed = decl.directed
                    p.graph_weighted = decl.weighted
                    p.log(f"Graph '{decl.name}' detected (directed={decl.directed}, weighted={decl.weighted})")
                elif isinstance(decl, ArrayDecl):
                    p.has_array = True
                    p.array_name = decl.name
                    p.array_size = decl.size_var
                    p.array_type = decl.elem_type
                    p.log(f"Array '{decl.name}[{decl.size_var}]' of {decl.elem_type} detected")
                elif isinstance(decl, GridDecl):
                    p.has_grid = True
                    p.grid_name = decl.name
                    p.grid_rows = decl.rows_var
                    p.grid_cols = decl.cols_var
                    p.grid_type = decl.elem_type

        # ── Tree operation rules ──────────────────────────────────────────
        if p.has_tree:
            path_ops = self.ops & {'path_sum', 'path_min', 'path_max'}
            has_update = 'point_update' in self.ops

            if path_ops:
                p.use_hld = True
                p.log(f"Tree + {path_ops}: emitting HLD (Heavy-Light Decomposition)")

                if has_update:
                    p.use_bit = True
                    p.log("point_update detected: BIT under HLD for O(log²n) updates")
                else:
                    p.use_bit = True  # still need BIT for path queries
                    p.log("No updates: BIT for path sums (simpler, still fast)")

            if 'lca' in self.ops and not path_ops:
                # LCA only — binary lifting is simpler/faster than HLD
                p.use_binary_lifting = True
                p.log(f"LCA only (no path ops): binary lifting O(n log n) prep, O(log n) query")

            if 'lca' in self.ops and path_ops:
                p.log("LCA with path ops: HLD handles LCA implicitly")

        # ── Array operation rules ─────────────────────────────────────────
        if 'range_update' in self.ops and 'range_query' in self.ops:
            p.use_segtree_lazy = True
            p.log("range_update + range_query: lazy segment tree")
        elif 'range_query' in self.ops and 'point_update' in self.ops:
            p.use_bit = True
            p.log("range_query + point_update: BIT (Fenwick tree)")
        elif 'range_query' in self.ops:
            p.use_sparse_table = True
            p.log("range_query only (no updates): sparse table for O(1) RMQ")
        elif 'point_update' in self.ops and not p.use_bit:
            p.use_bit = True
            p.log("point_update: BIT")

        # ── Graph operation rules ─────────────────────────────────────────
        if 'shortest_path' in self.ops:
            if p.graph_weighted:
                # Could be negative — but we default to Dijkstra and warn
                p.use_dijkstra = True
                p.log("shortest_path on weighted graph: Dijkstra with priority_queue")
            else:
                p.log("shortest_path on unweighted graph: 0-1 BFS / standard BFS")
                p.use_bfs_grid = False  # BFS emitted in main

        if 'mst' in self.ops:
            p.use_dsu = True
            p.log("MST: Kruskal's algorithm with DSU (Union-Find)")

        if 'scc' in self.ops:
            p.use_kosaraju = True
            p.log("SCC: Kosaraju's algorithm")

        if 'topo_sort' in self.ops:
            p.use_topo = True
            p.log("Topological sort: Kahn's BFS-based algorithm")

        # ── Grid operation rules ──────────────────────────────────────────
        if p.has_grid and ('bfs' in self.ops or 'dfs' in self.ops):
            p.use_bfs_grid = True
            p.log(f"Grid + {'bfs' if 'bfs' in self.ops else 'dfs'}: emitting grid traversal with dx/dy arrays")

        # ── Output ───────────────────────────────────────────────────────
        if self.program.output:
            p.output_mode = self.program.output.mode
            p.output_type = self.program.output.out_type

        return p