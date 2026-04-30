"""
AST Visualizer using Graphviz
Renders the AST as a PNG/SVG/PDF graph
"""
import os
from ast_nodes import (
    Node, ProgramNode, ConstraintsBlock, Constraint,
    InputBlock, ArrayDecl, TreeDecl, GraphDecl, GridDecl, ScalarDecl,
    OperationsBlock, Operation, OutputBlock
)


class ASTVisualizer:
    """Convert AST to Graphviz dot format."""

    def __init__(self):
        self.nodes = []
        self.edges = []
        self.counter = 0

    def new_id(self):
        self.counter += 1
        return f"node_{self.counter}"

    def add_node(self, node_id: str, label: str, shape="box"):
        self.nodes.append(f'  {node_id} [label="{label}", shape="{shape}"];')

    def add_edge(self, from_id: str, to_id: str, label: str = ""):
        if label:
            self.edges.append(f'  {from_id} -> {to_id} [label="{label}"];')
        else:
            self.edges.append(f'  {from_id} -> {to_id};')

    def visit(self, node: Node) -> str:
        if node is None:
            return None

        if isinstance(node, ProgramNode):
            nid = self.new_id()
            self.add_node(nid, f"Program: {node.name}", "ellipse")

            if node.constraints:
                cid = self.visit(node.constraints)
                self.add_edge(nid, cid, "constraints")

            if node.input_block:
                iid = self.visit(node.input_block)
                self.add_edge(nid, iid, "input")

            if node.operations:
                oid = self.visit(node.operations)
                self.add_edge(nid, oid, "operations")

            if node.output:
                outid = self.visit(node.output)
                self.add_edge(nid, outid, "output")

            return nid

        elif isinstance(node, ConstraintsBlock):
            nid = self.new_id()
            self.add_node(nid, "Constraints", "box")
            for c in node.constraints:
                cid = self.visit(c)
                self.add_edge(nid, cid)
            return nid

        elif isinstance(node, Constraint):
            nid = self.new_id()
            label = f"{node.var} {node.op} {node.value}"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, InputBlock):
            nid = self.new_id()
            self.add_node(nid, "Input", "box")
            for d in node.decls:
                did = self.visit(d)
                self.add_edge(nid, did)
            return nid

        elif isinstance(node, ArrayDecl):
            nid = self.new_id()
            label = f"Array: {node.name}[{node.size_var}]\\nof {node.elem_type}"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, TreeDecl):
            nid = self.new_id()
            mods = []
            if node.weighted: mods.append("weighted")
            if node.directed: mods.append("directed")
            if node.rooted: mods.append("rooted")
            mod_str = ", ".join(mods)
            label = f"Tree: {node.name}\\n{node.size_var} nodes\\n({mod_str})"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, GraphDecl):
            nid = self.new_id()
            mods = []
            if node.weighted: mods.append("weighted")
            if node.directed: mods.append("directed")
            mod_str = ", ".join(mods) if mods else "unweighted"
            label = f"Graph: {node.name}\\n{node.nodes_var} nodes, {node.edges_var} edges\\n({mod_str})"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, GridDecl):
            nid = self.new_id()
            label = f"Grid: {node.name}\\n[{node.rows_var}][{node.cols_var}]\\nof {node.elem_type}"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, ScalarDecl):
            nid = self.new_id()
            label = f"Scalar: {node.name}: {node.var_type}"
            self.add_node(nid, label, "record")
            return nid

        elif isinstance(node, OperationsBlock):
            nid = self.new_id()
            self.add_node(nid, "Operations", "box")
            for op in node.ops:
                oid = self.visit(op)
                self.add_edge(nid, oid)
            return nid

        elif isinstance(node, Operation):
            nid = self.new_id()
            self.add_node(nid, node.name, "ellipse")
            return nid

        elif isinstance(node, OutputBlock):
            nid = self.new_id()
            label = f"Output\\n{node.mode}: {node.out_type}"
            self.add_node(nid, label, "record")
            return nid

        else:
            nid = self.new_id()
            self.add_node(nid, type(node).__name__, "box")
            return nid

    def to_dot(self, root: ProgramNode) -> str:
        self.nodes = []
        self.edges = []
        self.counter = 0

        self.visit(root)

        dot = "digraph AST {\n"
        dot += "  rankdir=TB;\n"
        dot += "  node [fontname=Helvetica];\n"
        dot += "  edge [fontname=Helvetica];\n"
        dot += "\n"
        dot += "\n".join(self.nodes) + "\n"
        dot += "\n".join(self.edges) + "\n"
        dot += "}\n"

        return dot

    def save(self, root: ProgramNode, output_file: str, format: str = "png"):
        """Generate and save AST visualization."""
        dot_code = self.to_dot(root)

        # Create temporary dot file
        dot_file = output_file.replace(f".{format}", ".dot")

        with open(dot_file, "w") as f:
            f.write(dot_code)

        # Run graphviz
        cmd = f"dot -T{format} {dot_file} -o {output_file}"
        ret = os.system(cmd)

        if ret == 0:
            print(f"AST visualization saved: {output_file}")
            # Clean up dot file
            os.remove(dot_file)
        else:
            print(f"Failed to generate visualization (graphviz may not be installed)")
            print(f"   Dot file saved at: {dot_file}")

    def to_text_tree(self, root: ProgramNode) -> str:
        """Generate a text-based tree visualization."""
        lines = []

        def visit(node, prefix="", is_last=True):
            if node is None:
                return

            connector = "└── " if is_last else "├── "
            next_prefix = prefix + ("    " if is_last else "│   ")

            if isinstance(node, ProgramNode):
                label = f"Program: {node.name}"
                lines.append(prefix + connector + label)
                children = [
                    (node.constraints, "constraints"),
                    (node.input_block, "input"),
                    (node.operations, "operations"),
                    (node.output, "output"),
                ]
                for child, name in children:
                    if child:
                        lines.append(next_prefix + f"├── {name}")
                        visit(child, next_prefix + "│   ", False)

            elif isinstance(node, ConstraintsBlock):
                for i, c in enumerate(node.constraints):
                    is_last_c = (i == len(node.constraints) - 1)
                    visit(c, prefix, is_last_c)

            elif isinstance(node, Constraint):
                label = f"{node.var} {node.op} {node.value}"
                lines.append(prefix + connector + label)

            elif isinstance(node, InputBlock):
                for i, d in enumerate(node.decls):
                    is_last_d = (i == len(node.decls) - 1)
                    visit(d, prefix, is_last_d)

            elif isinstance(node, ArrayDecl):
                label = f"Array: {node.name}[{node.size_var}] of {node.elem_type}"
                lines.append(prefix + connector + label)

            elif isinstance(node, TreeDecl):
                mods = []
                if node.weighted: mods.append("weighted")
                if node.directed: mods.append("directed")
                mod_str = f" ({', '.join(mods)})" if mods else ""
                label = f"Tree: {node.name} of {node.size_var} nodes{mod_str}"
                lines.append(prefix + connector + label)

            elif isinstance(node, GraphDecl):
                mods = []
                if node.weighted: mods.append("weighted")
                if node.directed: mods.append("directed")
                mod_str = f" ({', '.join(mods)})" if mods else ""
                label = f"Graph: {node.name} {node.nodes_var} nodes, {node.edges_var} edges{mod_str}"
                lines.append(prefix + connector + label)

            elif isinstance(node, GridDecl):
                label = f"Grid: {node.name}[{node.rows_var}][{node.cols_var}] of {node.elem_type}"
                lines.append(prefix + connector + label)

            elif isinstance(node, ScalarDecl):
                label = f"Scalar: {node.name}: {node.var_type}"
                lines.append(prefix + connector + label)

            elif isinstance(node, OperationsBlock):
                for i, op in enumerate(node.ops):
                    is_last_op = (i == len(node.ops) - 1)
                    visit(op, prefix, is_last_op)

            elif isinstance(node, Operation):
                lines.append(prefix + connector + node.name)

            elif isinstance(node, OutputBlock):
                label = f"Output: {node.mode} {node.out_type}"
                lines.append(prefix + connector + label)

        visit(root)
        return "\n".join(lines)
