from lexer import Lexer, Token, TT, LexError
from ast_nodes import *
from typing import List, Optional

class ParseError(Exception):
    def __init__(self, msg, line=0, col=0):
        super().__init__(f"ParseError at L{line}: {msg}")
        self.line = line

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    # ── helpers ──────────────────────────────────
    def peek(self, offset=0) -> Token:
        p = self.pos + offset
        return self.tokens[p] if p < len(self.tokens) else self.tokens[-1]

    def check(self, *types) -> bool:
        return self.peek().type in types

    def advance(self) -> Token:
        t = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return t

    def consume(self, *types) -> Token:
        if self.check(*types):
            return self.advance()
        got = self.peek()
        raise ParseError(
            f"Expected {[t.name for t in types]}, got {got.type.name} ({got.value!r})",
            got.line
        )

    def skip_newlines(self):
        while self.check(TT.NEWLINE):
            self.advance()

    def current_line(self):
        return self.peek().line

    # ── grammar ──────────────────────────────────
    def parse(self) -> ProgramNode:
        self.skip_newlines()
        self.consume(TT.PROBLEM)
        name_tok = self.consume(TT.STRING)
        self.skip_newlines()

        node = ProgramNode(name=name_tok.value, line=name_tok.line)

        while not self.check(TT.EOF):
            self.skip_newlines()
            if self.check(TT.EOF): break

            t = self.peek()
            if t.type == TT.CONSTRAINTS:
                node.constraints = self.parse_constraints()
            elif t.type == TT.INPUT:
                node.input_block = self.parse_input()
            elif t.type == TT.OPERATIONS:
                node.operations = self.parse_operations()
            elif t.type == TT.OUTPUT:
                node.output = self.parse_output()
            else:
                self.advance()  # skip unknown

        return node

    # ─────────────────────────────────────────────
    def parse_constraints(self) -> ConstraintsBlock:
        line = self.current_line()
        self.consume(TT.CONSTRAINTS)
        self.consume(TT.COLON)
        self.skip_newlines()
        self.consume(TT.INDENT)

        block = ConstraintsBlock(line=line)
        while not self.check(TT.DEDENT, TT.EOF):
            self.skip_newlines()
            if self.check(TT.DEDENT, TT.EOF): break
            c = self.parse_constraint()
            if c: block.constraints.append(c)
        self.skip_newlines()
        if self.check(TT.DEDENT): self.advance()
        return block

    def parse_constraint(self) -> Optional[Constraint]:
        line = self.current_line()
        if not (self.check(TT.IDENT) or self.peek().type in (TT.IDENT,)):
            # variable name might be a keyword like 'n', 'q' — treat IDENT
            tok = self.advance()
            return None

        var_tok = self.advance()
        var = var_tok.value

        if self.check(TT.LEQ, TT.GEQ, TT.EQ, TT.LANGLE, TT.RANGLE):
            op_tok = self.advance()
            op = op_tok.value
        else:
            self.skip_newlines()
            return None

        if self.check(TT.NUMBER):
            val_tok = self.advance()
            val = int(val_tok.value)
        else:
            val = 0

        self.skip_newlines()
        return Constraint(var=var, op=op, value=val, line=line)

    # ─────────────────────────────────────────────
    def parse_input(self) -> InputBlock:
        line = self.current_line()
        self.consume(TT.INPUT)
        self.consume(TT.COLON)
        self.skip_newlines()
        self.consume(TT.INDENT)

        block = InputBlock(line=line)
        while not self.check(TT.DEDENT, TT.EOF):
            self.skip_newlines()
            if self.check(TT.DEDENT, TT.EOF): break
            decl = self.parse_decl()
            if decl: block.decls.append(decl)
        self.skip_newlines()
        if self.check(TT.DEDENT): self.advance()
        return block

    def parse_decl(self):
        line = self.current_line()
        t = self.peek()

        if t.type == TT.ARRAY:
            return self.parse_array_decl()
        elif t.type == TT.TREE:
            return self.parse_tree_decl()
        elif t.type == TT.GRAPH:
            return self.parse_graph_decl()
        elif t.type == TT.GRID:
            return self.parse_grid_decl()
        elif t.type in (TT.INT, TT.LONG, TT.FLOAT, TT.BOOL, TT.CHAR, TT.STRING_TYPE):
            return self.parse_scalar_decl()
        else:
            self.advance()
            self.skip_newlines()
            return None

    def parse_array_decl(self) -> ArrayDecl:
        line = self.current_line()
        self.consume(TT.ARRAY)
        name_tok = self.consume(TT.IDENT)
        self.consume(TT.LBRACKET)
        size_tok = self.advance()  # size variable
        self.consume(TT.RBRACKET)
        self.consume(TT.OF)
        type_tok = self.advance()
        self.skip_newlines()
        return ArrayDecl(name=name_tok.value, size_var=size_tok.value, elem_type=type_tok.value, line=line)

    def parse_tree_decl(self) -> TreeDecl:
        line = self.current_line()
        self.consume(TT.TREE)
        name_tok = self.consume(TT.IDENT)
        self.consume(TT.OF)
        size_tok = self.advance()
        self.consume(TT.NODES)
        weighted = directed = False
        rooted = True
        while self.check(TT.WEIGHTED, TT.DIRECTED, TT.ROOTED):
            m = self.advance()
            if m.type == TT.WEIGHTED: weighted = True
            elif m.type == TT.DIRECTED: directed = True
            elif m.type == TT.ROOTED: rooted = True
        self.skip_newlines()
        return TreeDecl(name=name_tok.value, size_var=size_tok.value,
                        weighted=weighted, directed=directed, rooted=rooted, line=line)

    def parse_graph_decl(self) -> GraphDecl:
        line = self.current_line()
        self.consume(TT.GRAPH)
        name_tok = self.consume(TT.IDENT)
        self.consume(TT.OF)
        nodes_tok = self.advance()
        self.consume(TT.NODES)
        edges_tok = None
        if self.check(TT.COMMA):
            self.advance()
            edges_tok = self.advance()
            if self.check(TT.EDGES):
                self.advance()
        weighted = directed = False
        while self.check(TT.WEIGHTED, TT.DIRECTED):
            m = self.advance()
            if m.type == TT.WEIGHTED: weighted = True
            elif m.type == TT.DIRECTED: directed = True
        self.skip_newlines()
        return GraphDecl(name=name_tok.value, nodes_var=nodes_tok.value,
                         edges_var=edges_tok.value if edges_tok else 'm',
                         weighted=weighted, directed=directed, line=line)

    def parse_grid_decl(self) -> GridDecl:
        line = self.current_line()
        self.consume(TT.GRID)
        name_tok = self.consume(TT.IDENT)
        self.consume(TT.LBRACKET)
        rows_tok = self.advance()
        self.consume(TT.RBRACKET)
        self.consume(TT.LBRACKET)
        cols_tok = self.advance()
        self.consume(TT.RBRACKET)
        elem_type = 'char'
        if self.check(TT.OF):
            self.advance()
            elem_type = self.advance().value
        self.skip_newlines()
        return GridDecl(name=name_tok.value, rows_var=rows_tok.value,
                        cols_var=cols_tok.value, elem_type=elem_type, line=line)

    def parse_scalar_decl(self) -> ScalarDecl:
        line = self.current_line()
        type_tok = self.advance()
        name_tok = self.advance()
        self.skip_newlines()
        return ScalarDecl(name=name_tok.value, var_type=type_tok.value, line=line)

    # ─────────────────────────────────────────────
    def parse_operations(self) -> OperationsBlock:
        line = self.current_line()
        self.consume(TT.OPERATIONS)
        self.consume(TT.COLON)
        self.skip_newlines()
        self.consume(TT.INDENT)

        OP_TYPES = {
            TT.LCA, TT.PATH_SUM, TT.PATH_MIN, TT.PATH_MAX,
            TT.POINT_UPDATE, TT.RANGE_QUERY, TT.RANGE_UPDATE,
            TT.SHORTEST_PATH, TT.MST, TT.SCC, TT.BFS, TT.DFS, TT.TOPO_SORT
        }

        block = OperationsBlock(line=line)
        while not self.check(TT.DEDENT, TT.EOF):
            self.skip_newlines()
            if self.check(TT.DEDENT, TT.EOF): break
            t = self.peek()
            if t.type in OP_TYPES or t.type == TT.IDENT:
                block.ops.append(Operation(name=self.advance().value, line=t.line))
            else:
                self.advance()
            self.skip_newlines()
        if self.check(TT.DEDENT): self.advance()
        return block

    # ─────────────────────────────────────────────
    def parse_output(self) -> OutputBlock:
        line = self.current_line()
        self.consume(TT.OUTPUT)
        self.consume(TT.COLON)
        self.skip_newlines()
        self.consume(TT.INDENT)

        mode = 'single'
        out_type = 'int'

        while not self.check(TT.DEDENT, TT.EOF):
            self.skip_newlines()
            if self.check(TT.DEDENT, TT.EOF): break
            t = self.peek()
            if t.type == TT.PER_QUERY:
                self.advance()
                mode = 'per_query'
                if self.peek().type in (TT.INT, TT.LONG, TT.FLOAT, TT.BOOL, TT.CHAR, TT.STRING_TYPE, TT.IDENT):
                    out_type = self.advance().value
            elif t.type == TT.SINGLE:
                self.advance()
                mode = 'single'
                if self.peek().type in (TT.INT, TT.LONG, TT.FLOAT, TT.BOOL, TT.CHAR, TT.STRING_TYPE, TT.IDENT):
                    out_type = self.advance().value
            else:
                self.advance()
            self.skip_newlines()

        if self.check(TT.DEDENT): self.advance()
        return OutputBlock(mode=mode, out_type=out_type, line=line)


def parse_source(source: str):
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()